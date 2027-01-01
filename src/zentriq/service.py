"""Audit lifecycle: quota -> queue -> LangGraph -> persistence -> RAG ingest."""

from __future__ import annotations

import asyncio
import logging
import re
import shutil
import time
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import urlparse

import httpx
from sqlalchemy import delete, select

from .audit import record_run_audit
from .browser import BrowserSession
from .code_review import run_code_review
from .config import get_settings
from .db import (
    consume_audit_credit,
    ensure_bootstrap,
    fail_stale_runs,
    get_session,
    get_usage,
)
from .entitlements import workspace_is_unlimited
from .events import bus
from .graph import zentriq_graph
from .guardrails import redact_obj, sanitize_model
from .llm_providers import active_llm_config
from .models import KnowledgeItem, Run, RunCase, Schedule, Workspace
from .pr_risk import assess_pr_risk
from .rag import remember_plan
from .retention import retention_loop_interval, run_retention_cleanup
from .schemas import CreateRunRequest, TestPlan
from .secret_box import decrypt, decrypt_config_secrets, encrypt_config_secrets
from .security import SSRFGuard
from .stability import record_plan_history

log = logging.getLogger("zentriq.service")


def effective_run_timeout() -> float:
    settings = get_settings()
    return float(max(10, min(int(settings.zentriq_run_timeout_sec), int(settings.zentriq_audit_timeout_sec))))


def _security_summary(guard: SSRFGuard | None, holder: dict | None) -> dict:
    data = dict((holder or {}).get("security") or {})
    data["blocked_ssrf"] = guard.blocked_stats() if guard is not None else {"count": 0, "by_reason": {}, "samples": []}
    return data


class RunConflict(RuntimeError):
    """A run for the same URL is already queued or executing."""


async def create_run_record(workspace: Workspace, req: CreateRunRequest) -> Run:
    settings = get_settings()
    guard = SSRFGuard(allow_private=settings.zentriq_allow_private_targets)
    try:
        url = await asyncio.wait_for(guard.validate_target(req.url), timeout=30)
    except TimeoutError as exc:
        raise ValueError(
            "DNS lookup for the target is taking too long; check the URL and retry in a moment"
        ) from exc

    async with get_session() as session:
        ws = await session.get(Workspace, workspace.id)
        if ws is None:
            raise PermissionError("Workspace not found")
        allowed = [
            d.strip().lower().lstrip(".")
            for d in ((ws.settings or {}).get("allowed_domains") or [])
            if isinstance(d, str) and d.strip()
        ]
        host = (urlparse(url).hostname or "").lower()
        if allowed and not any(host == d or host.endswith("." + d) for d in allowed):
            raise ValueError(
                f"Target host '{host}' is outside this workspace's allowed crawl domains. "
                "Update the allowlist in Settings → Crawling."
            )
        unlimited = await workspace_is_unlimited(session, ws.id)
        if not unlimited:
            active = await session.scalar(
                select(Run.id)
                .where(
                    Run.workspace_id == ws.id,
                    Run.url == url,
                    Run.status.in_(("QUEUED", "RUNNING")),
                )
                .limit(1)
            )
            if active is not None:
                raise RunConflict(
                    "An audit for this URL is already queued or running. Wait for it to finish."
                )
        await consume_audit_credit(session, ws)
        run_config = dict(req.config or {})
        if req.cases is not None:
            run_config["cases"] = req.cases
        run_config.setdefault("triggered_by", "api")
        # Encrypt auth headers/cookies/passwords before persisting run.config.
        run_config = encrypt_config_secrets(run_config)
        run = Run(
            workspace_id=ws.id,
            url=url,
            context=req.context.strip(),
            role_or_state=req.role_or_state.strip() or "guest",
            max_cases=req.max_cases or settings.zentriq_max_cases,
            product=req.product,
            config=run_config,
            status="QUEUED",
        )
        session.add(run)
        await session.commit()
        await session.refresh(run)
    return run


async def _persist_plan(run_id: uuid.UUID, plan: TestPlan) -> None:
    plan = sanitize_model(plan)
    async with get_session() as session:
        run = await session.get(Run, run_id)
        if run is None:
            return
        run.plan = plan.model_dump(mode="json")
        await session.execute(delete(RunCase).where(RunCase.run_id == run_id))
        for tc in plan.test_cases:
            session.add(
                RunCase(
                    run_id=run_id,
                    case_id=tc.id,
                    priority=tc.priority,
                    category=tc.category,
                    title=tc.title[:1000],
                    status=tc.status,
                    healed=tc.healed,
                    screenshot_path=(tc.screenshot_path or None),
                )
            )
        await session.commit()



def _compare_png(current: Path, baseline: Path, out_path: Path) -> dict | None:
    try:
        from PIL import Image, ImageChops
    except Exception:  # noqa: BLE001 - pillow is optional at runtime
        return None
    try:
        first = Image.open(current).convert("RGB")
        second = Image.open(baseline).convert("RGB")
    except Exception:  # noqa: BLE001
        return None
    if first.size != second.size:
        second = second.resize(first.size)
    diff = ImageChops.difference(first, second).convert("L")
    histogram = diff.histogram()
    changed = sum(histogram[16:])
    total = first.width * first.height or 1
    try:
        diff.save(out_path)
    except Exception:  # noqa: BLE001
        pass
    return {
        "pct": round(changed / total * 100, 2),
        "changed_px": changed,
        "width": first.width,
        "height": first.height,
    }


async def _visual_regression(session, run: Run) -> dict | None:  # noqa: ANN001
    """Compare the landing screenshot with the previous completed run for the same URL."""
    settings = get_settings()
    current = settings.runs_dir / str(run.id) / "screenshots" / "landing.png"
    if not current.exists():
        return None
    previous = (
        await session.execute(
            select(Run)
            .where(
                Run.workspace_id == run.workspace_id,
                Run.url == run.url,
                Run.status == "COMPLETED",
                Run.id != run.id,
            )
            .order_by(Run.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if previous is None:
        return None
    baseline = settings.runs_dir / str(previous.id) / "screenshots" / "landing.png"
    if not baseline.exists():
        return None
    result = _compare_png(current, baseline, settings.runs_dir / str(run.id) / "visual_diff.png")
    if result is None:
        return None
    result["baseline"] = str(previous.id)
    return result


async def _perform_login(session_obj, spec: dict, target_url: str) -> None:  # noqa: ANN001
    """Fill and submit a login form so authenticated routes can be audited."""
    username_selector = str(
        spec.get("username_selector")
        or "input[type=email], input[name=email], input[name=username], #username, #email"
    ).strip()
    password_selector = str(
        spec.get("password_selector") or "input[type=password], #password"
    ).strip()
    submit_selector = str(
        spec.get("submit_selector") or "button[type=submit], input[type=submit]"
    ).strip()
    username = str(spec.get("username") or "")
    password = str(spec.get("password") or "")
    if not (username and password):
        log.warning("login spec missing username/password; skipping scripted login")
        return
    page = await session_obj.new_page()
    try:
        await page.goto(str(spec.get("url") or target_url), wait_until="domcontentloaded", timeout=30000)
        await page.fill(username_selector, username, timeout=8000)
        await page.fill(password_selector, password, timeout=8000)
        await page.click(submit_selector, timeout=8000)
        try:
            await page.wait_for_load_state("networkidle", timeout=8000)
        except Exception:  # noqa: BLE001
            pass
        await page.wait_for_timeout(800)
    finally:
        await page.close()



async def _send_outbound_webhook(run: Run, plan: TestPlan, elapsed: float) -> None:
    async with get_session() as session:
        workspace = await session.get(Workspace, run.workspace_id)
        target = str((workspace.settings or {}).get("webhook_url") or "").strip()
    if not target:
        return
    payload = {
        "event": "run.completed",
        "run_id": str(run.id),
        "workspace_id": str(run.workspace_id),
        "url": run.url,
        "product": run.product,
        "status": run.status,
        "counts": plan.counts(),
        "elapsed_sec": round(elapsed, 2),
        "gate": (run.stats or {}).get("gate"),
        "visual_diff_pct": (run.stats or {}).get("visual_diff_pct"),
    }
    try:
        async with httpx.AsyncClient(timeout=6.0) as client:
            await client.post(
                target,
                json=payload,
                headers={"X-Zentriq-Event": "run.completed"},
            )
    except Exception as exc:  # noqa: BLE001
        log.warning("outbound webhook failed for %s: %s", run.id, exc)



def _case_key(tc) -> tuple[str, str]:
    title = " ".join(re.findall(r"[a-z0-9]+", (tc.title or "").lower()))
    return (tc.action_type, title)


async def _baseline_comparison(session, run: Run, plan: TestPlan, visual: dict | None) -> dict:  # noqa: ANN001
    """Compare the current PR run against a completed baseline when one exists."""
    settings = get_settings()
    config = run.config or {}
    baseline: Run | None = None
    requested = config.get("baseline_run_id")
    if requested:
        try:
            baseline = await session.get(Run, uuid.UUID(str(requested)))
        except (ValueError, TypeError):
            baseline = None
        if baseline is not None and (baseline.workspace_id != run.workspace_id or baseline.status != "COMPLETED"):
            baseline = None
        if baseline is None:
            return {"available": False, "reason": "Requested baseline run was not found in this workspace"}
    else:
        baseline_url = str(config.get("baseline_url") or run.url).strip()
        baseline = (
            await session.execute(
                select(Run)
                .where(
                    Run.workspace_id == run.workspace_id,
                    Run.url == baseline_url,
                    Run.status == "COMPLETED",
                    Run.id != run.id,
                    Run.created_at < run.created_at,
                )
                .order_by(Run.created_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if baseline is None:
            return {"available": False, "reason": "No completed baseline run found for this target"}
    if not baseline.plan:
        return {"available": False, "reason": "Baseline run has no stored plan"}
    try:
        baseline_plan = TestPlan.model_validate(baseline.plan)
    except Exception:  # noqa: BLE001
        return {"available": False, "reason": "Baseline plan could not be read"}
    before_map = {}
    for case in baseline_plan.test_cases:
        before_map.setdefault(_case_key(case), case)
    current_map = {}
    for case in plan.test_cases:
        current_map.setdefault(_case_key(case), case)
    rows: list[dict] = []
    regressions: list[dict] = []
    fixed: list[dict] = []
    unchanged = 0
    for key, current in current_map.items():
        if not getattr(current, "selected", True):
            continue
        before = before_map.get(key)
        if before is None:
            continue
        row = {
            "case_id": current.id,
            "baseline_case_id": before.id,
            "title": current.title,
            "before_status": before.status,
            "after_status": current.status,
        }
        rows.append(row)
        if before.status != "FAIL" and current.status == "FAIL":
            regressions.append(row)
        elif before.status == "FAIL" and current.status != "FAIL":
            fixed.append(row)
        else:
            unchanged += 1
    baseline_dir = settings.runs_dir / str(baseline.id)
    current_dir = settings.runs_dir / str(run.id)
    return {
        "available": True,
        "baseline_run_id": str(baseline.id),
        "baseline_url": baseline.url,
        "current_url": run.url,
        "route": urlparse(run.url).path or "/",
        "baseline_created_at": baseline.created_at.isoformat() if baseline.created_at else "",
        "counts": {
            "matched": len(rows),
            "regressions": len(regressions),
            "fixed": len(fixed),
            "unchanged": unchanged,
            "new_cases": len(current_map) - len(rows),
            "baseline_only": len(before_map) - len(rows),
        },
        "regressions": regressions[:20],
        "fixed": fixed[:20],
        "cases": rows[:40],
        "visual_diff_pct": visual.get("pct") if visual else None,
        "visual_baseline_run_id": visual.get("baseline") if visual else None,
        "baseline_screenshot_available": (baseline_dir / "screenshots" / "landing.png").exists(),
        "current_screenshot_available": (current_dir / "screenshots" / "landing.png").exists(),
    }


async def _maybe_inline_review_comments(run: Run, plan: TestPlan) -> None:
    """Opt-in inline PR comments for the strongest validated findings.

    Off by default (ZENTRIQ_CODE_REVIEW_INLINE_COMMENTS): the summary comment
    already carries findings, and inline comments are a visible GitHub action
    that should only be enabled once live false-positive rates are known.
    """
    from . import github_app

    settings = get_settings()
    if not settings.zentriq_code_review_inline_comments:
        return
    config = run.config or {}
    repo = str(config.get("repo") or "").strip()
    try:
        pr_number = int(config.get("pr_number") or 0)
    except (TypeError, ValueError):
        return
    review = (run.stats or {}).get("code_review") or {}
    findings = review.get("findings") or []
    if not repo or not pr_number or not findings:
        return
    try:
        await github_app.post_inline_review_comments(
            repo,
            pr_number,
            str(config.get("head_sha") or ""),
            findings,
        )
    except Exception as exc:  # noqa: BLE001 - inline comments are best-effort
        log.warning("inline review comments failed for %s: %s", run.id, type(exc).__name__)


async def _maybe_check_run(run: Run, plan: TestPlan) -> None:
    from . import github_app

    if not github_app.configured():
        return
    config = run.config or {}
    repo = str(config.get("repo") or "").strip()
    head_sha = str(config.get("head_sha") or "").strip()
    if not repo or not head_sha:
        return
    counts = plan.counts()
    gate = (run.stats or {}).get("gate")
    failed = [c for c in plan.test_cases if c.status == "FAIL"]
    conclusion = "failure" if gate == "BLOCKED" else "success"
    pr_report = (run.stats or {}).get("pr_report") if plan.product == "pr" else None
    summary = (
        f"{counts.get('PASS', 0)} passed, {counts.get('FAIL', 0)} failed, "
        f"{counts.get('BLOCKED', 0)} blocked. Gate: {gate or 'n/a'}."
    )
    if pr_report:
        summary = str(pr_report.get("summary") or summary)
    cr = (run.stats or {}).get("code_review") or {}
    if cr:
        cr_counts = cr.get("counts") or {}
        summary += (
            f" Code review: {cr.get('status', 'skipped')}, "
            f"{cr_counts.get('total', 0)} finding(s), code gate "
            f"{(cr.get('gate') or {}).get('code_gate', 'PASS')}."
        )
    if failed:
        summary += "\n\n" + "\n".join(
            f"- {c.id} {c.priority}: {c.title} — {c.actual_result[:160]}" for c in failed[:5]
        )
    base = get_settings().public_base_url.rstrip("/")
    try:
        await github_app.create_check_run(
            repo=repo,
            head_sha=head_sha,
            conclusion=conclusion,
            title=f"Zentriq: {counts.get('FAIL', 0)} failed",
            summary=summary,
            details_url=f"{base}/app",
        )
    except Exception as exc:  # noqa: BLE001
        log.warning("GitHub check run failed for %s: %s", run.id, exc)


async def _finish_run(
    run_id: uuid.UUID,
    *,
    status: str,
    plan: TestPlan | None,
    usage: dict,
    elapsed: float,
    error: str | None = None,
    artifact_dir: str | None = None,
    security: dict | None = None,
    code_review: dict | None = None,
) -> None:
    if plan is not None:
        plan = sanitize_model(plan)
    async with get_session() as session:
        run = await session.get(Run, run_id)
        if run is None:
            return
        run.status = status
        run.error = error
        run.elapsed_sec = round(elapsed, 2)
        run.tokens_in = int(usage.get("tokens_in", 0))
        run.tokens_out = int(usage.get("tokens_out", 0))
        run.cost_usd = float(usage.get("cost_usd", 0.0))
        run.finished_at = datetime.now(UTC)
        config_now = dict(run.config or {})
        auth_now = dict(config_now.get("auth") or {})
        if isinstance(auth_now.get("login"), dict):
            login_now = dict(auth_now["login"])
            login_now.pop("password", None)
            auth_now["login"] = login_now
            config_now["auth"] = auth_now
            run.config = config_now
        visual = (
            await _visual_regression(session, run)
            if status == "COMPLETED" and plan is not None
            else None
        )
        comparison = (
            await _baseline_comparison(session, run, plan, visual)
            if plan is not None and plan.product == "pr"
            else None
        )
        run_obj = run
        if artifact_dir:
            run.artifact_dir = artifact_dir
        if plan is not None:
            run.plan = plan.model_dump(mode="json")
            gate = None
            if plan.product == "pr":
                p0p1 = [c for c in plan.test_cases if c.status == "FAIL" and c.priority in ("P0", "P1")]
                gate = "BLOCKED" if p0p1 else "PASS"
            run.stats = {
                "counts": plan.counts(),
                "product": plan.product,
                "gate": gate,
                "model": usage.get("model"),
                "via": usage.get("via"),
                "llm_key": usage.get("llm_key") or "server",
                "llm_provider": usage.get("llm_provider") or "openrouter",
                "planner_error": usage.get("error"),
                "planner_ms": usage.get("plan_ms"),
                "visual_diff_pct": visual["pct"] if visual else None,
                "visual_baseline": visual["baseline"] if visual else None,
                "tokens_in": run.tokens_in,
                "tokens_out": run.tokens_out,
                "cost_usd": run.cost_usd,
            }
            if plan.optimization_report is not None:
                run.stats["optimization"] = {
                    "counts": plan.optimization_report.counts,
                    "summary": plan.optimization_report.summary,
                    "method": plan.optimization_report.method,
                }
            if plan.product == "pr":
                from .pr_report import build_pr_report

                risk = plan.pr_risk or assess_pr_risk(run.config or {})
                plan.pr_risk = risk
                run.stats["pr_risk"] = risk.model_dump(mode="json")
                run.stats["comparison"] = comparison
                run.stats["pr_report"] = build_pr_report(
                    plan,
                    {
                        "status": status,
                        "elapsed_sec": round(elapsed, 2),
                        "tokens_in": run.tokens_in,
                        "tokens_out": run.tokens_out,
                        "cost_usd": run.cost_usd,
                        "model": usage.get("model"),
                        "via": usage.get("via"),
                        "generated_at": datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC"),
                    },
                    (run.config or {}).get("changed_paths"),
                    pr_risk=risk,
                    comparison=comparison,
                    code_review=code_review,
                )
                run.stats["gate"] = (run.stats["pr_report"] or {}).get("gate") or gate
        if plan is not None and plan.test_selection is not None:
            run.stats["test_selection"] = {
                "mode": plan.test_selection.mode,
                "selected_count": plan.test_selection.selected_count,
                "skipped_count": plan.test_selection.skipped_count,
                "summary": plan.test_selection.summary,
            }
        if code_review is not None:
            run.stats = {**(run.stats or {}), "code_review": code_review}
        if plan is not None:
            try:
                await record_plan_history(session, run_id=run_id, workspace_id=run.workspace_id, plan=plan)
            except Exception as exc:  # noqa: BLE001
                log.warning("case history recording failed for %s: %s", run_id, exc)
        if run.started_at is None:
            run.started_at = datetime.now(UTC)
        # Structured audit trail (actor, risk, blocked attempts, token usage).
        try:
            audit_payload = await record_run_audit(
                session,
                run,
                plan,
                usage,
                security=security,
                artifact_dir=Path(artifact_dir) if artifact_dir else get_settings().runs_dir / str(run_id),
            )
            run.stats = {
                **(run.stats or {}),
                "audit": {
                    "actor": audit_payload.get("actor"),
                    "risk_score": audit_payload.get("risk_score"),
                    "risk_level": audit_payload.get("risk_level"),
                    "blocked_ssrf": audit_payload.get("blocked_ssrf"),
                    "injection_attempts": audit_payload.get("injection_attempts"),
                    "secrets_redacted": audit_payload.get("secrets_redacted"),
                    "artifact": f"/api/v1/runs/{run_id}/artifacts/audit",
                },
            }
        except Exception as exc:  # noqa: BLE001 - audit must not lose run results
            log.warning("audit trail failed for %s: %s", run_id, exc)

        usage_row = await get_usage(session, run.workspace_id)
        usage_row.tokens_in += run.tokens_in
        usage_row.tokens_out += run.tokens_out
        usage_row.cost_usd += run.cost_usd
        if status == "FAILED" and not run.quota_refunded:
            # A FAILED run is an infrastructure failure (timeout/interruption), not test
            # failures (those are COMPLETED with FAIL cases). Never charge for it.
            run.quota_refunded = True
            usage_row.audits_used = max(0, usage_row.audits_used - 1)
            run.stats = {**(run.stats or {}), "credit_refunded": True}

        await session.commit()

    if plan is not None:
        await _send_outbound_webhook(run_obj, plan, elapsed)
        try:
            async with get_session() as session:
                await remember_plan(session, (await session.get(Run, run_id)).workspace_id, plan)
                await session.commit()
        except Exception as exc:  # noqa: BLE001
            log.warning("RAG ingest failed for %s: %s", run_id, exc)
        if plan.product == "pr":
            await _maybe_comment(run_obj, plan)
            await _maybe_check_run(run_obj, plan)
            await _maybe_inline_review_comments(run_obj, plan)
        if (run.config or {}).get("file_issues"):
            try:
                await file_run_issues(run_obj, plan)
            except Exception as exc:  # noqa: BLE001
                log.warning("GitHub issue filing failed for %s: %s", run_id, exc)


async def process_run(run_id: uuid.UUID) -> None:
    settings = get_settings()
    started = time.perf_counter()

    async with get_session() as session:
        run = await session.get(Run, run_id)
        if run is None:
            return
        workspace_id = run.workspace_id
        url = run.url
        context = run.context
        role_or_state = run.role_or_state
        max_cases = run.max_cases
        product = run.product or "web"
        config = decrypt_config_secrets(run.config or {})
        ws = await session.get(Workspace, workspace_id)
        ws_settings = (ws.settings or {}) if ws else {}
        llm_cfg = active_llm_config(ws_settings, settings)
        llm_api_key = llm_cfg["workspace_key"]
        knowledge = (
            await session.execute(
                select(KnowledgeItem)
                .where(KnowledgeItem.workspace_id == workspace_id)
                .order_by(KnowledgeItem.created_at)
            )
        ).scalars().all()

    auth = config.get("auth") or {}
    auth_headers = auth.get("headers") or {}
    auth_cookies = auth.get("cookies") or {}
    login_spec = auth.get("login") or {}
    if not login_spec and auth.get("use_admin"):
        saved = (ws_settings.get("admin_login") or {})
        if not saved.get("username") or not saved.get("password_enc"):
            raise ValueError(
                "Admin login is enabled but no saved credentials exist. "
                "Save them in Settings -> Authentication."
            )
        login_spec = {
            "url": saved.get("url") or url,
            "username": saved.get("username") or "",
            "password": decrypt(saved["password_enc"]),
            "username_selector": saved.get("username_selector") or "",
            "password_selector": saved.get("password_selector") or "",
            "submit_selector": saved.get("submit_selector") or "",
        }
        auth = dict(auth)
        auth["login"] = login_spec
        config = dict(config)
        config["auth"] = auth
    if auth.get("use_admin") and role_or_state in ("", "guest"):
        role_or_state = "admin"

    if product in ("api", "voice"):
        timeout = effective_run_timeout()
        try:
            await asyncio.wait_for(
                run_http_product(run_id, url, product, config, auth_headers),
                timeout=timeout,
            )
        except TimeoutError:
            elapsed = time.perf_counter() - started
            await _finish_run(
                run_id,
                status="FAILED",
                plan=None,
                usage={},
                elapsed=elapsed,
                error=f"Run exceeded {timeout:.0f}s budget",
                artifact_dir=str(settings.runs_dir / str(run_id)),
            )
            await bus.emit(
                str(run_id),
                "run_failed",
                phase="done",
                message=f"Run timed out after {timeout:.0f}s",
                payload={"error": "timeout"},
            )
        return

    run_dir = settings.runs_dir / str(run_id)
    shots_dir = run_dir / "screenshots"
    shots_dir.mkdir(parents=True, exist_ok=True)

    holder: dict = {
        "usage": {"tokens_in": 0, "tokens_out": 0, "cost_usd": 0.0, "via": "deterministic"},
        "plan": None,
    }
    session_obj: BrowserSession | None = None
    plan: TestPlan | None = None
    guard: SSRFGuard | None = None
    timeout_sec = effective_run_timeout()

    try:
        async with get_session() as db:
            db_run = await db.get(Run, run_id)
            if db_run is not None:
                db_run.status = "RUNNING"
                db_run.started_at = datetime.now(UTC)
                await db.commit()

        await bus.emit(
            str(run_id),
            "run_started",
            phase="init",
            message=f"Audit started for {url}",
            payload={"url": url, "role_or_state": role_or_state, "max_cases": max_cases},
        )

        guard = SSRFGuard(allow_private=settings.zentriq_allow_private_targets)
        await guard.validate_target(url)

        # PR pre-flight code review: deterministic-first, failure-isolated.
        # Runs before the browser starts so no Chromium sits idle on LLM waits;
        # any review failure degrades to today's changed-paths QA flow.
        if product == "pr":
            try:
                cr_overrides = config.get("code_review") if isinstance(config.get("code_review"), dict) else {}
                try:
                    cr_pr_number = int(config.get("pr_number") or 0)
                except (TypeError, ValueError):
                    cr_pr_number = 0
                code_review = await run_code_review(
                    repo=str(config.get("repo") or ""),
                    pr_number=cr_pr_number,
                    head_sha=str(config.get("head_sha") or ""),
                    llm_cfg=llm_cfg,
                    overrides=cr_overrides,
                )
                holder["code_review"] = code_review
                cr_meta = code_review.get("meta") or {}
                holder["usage"]["tokens_in"] = int(holder["usage"].get("tokens_in", 0)) + int(cr_meta.get("tokens_in") or 0)
                holder["usage"]["tokens_out"] = int(holder["usage"].get("tokens_out", 0)) + int(cr_meta.get("tokens_out") or 0)
                holder["usage"]["cost_usd"] = float(holder["usage"].get("cost_usd", 0.0)) + float(cr_meta.get("cost_usd") or 0.0)
                await bus.emit(
                    str(run_id),
                    "code_review",
                    phase="code_review",
                    message=(
                        f"Code review {code_review.get('status', 'skipped')}: "
                        f"{(code_review.get('counts') or {}).get('total', 0)} finding(s)"
                    ),
                    payload={
                        "status": code_review.get("status"),
                        "counts": code_review.get("counts") or {},
                        "gate": code_review.get("gate") or {},
                    },
                )
            except Exception as exc:  # noqa: BLE001 - review must never block QA
                log.warning("code review pre-flight failed: %s", type(exc).__name__)
                holder["code_review"] = {"status": "failed", "reason": type(exc).__name__, "findings": [], "counts": {"total": 0}, "gate": {"gate_mode": "shadow"}}

        device = config.get("device") or {}
        device_viewport = None
        if product == "mobile":
            device_viewport = {
                "width": int(device.get("width") or 390),
                "height": int(device.get("height") or 844),
            }
        session_obj = BrowserSession(
            guard,
            headless=settings.zentriq_headless,
            mobile=(product == "mobile"),
            headers=auth_headers,
            cookies=auth_cookies,
            base_url=url,
            viewport=device_viewport,
            user_agent=str(device.get("user_agent") or "") or None,
        )
        await session_obj.start()
        if login_spec:
            try:
                await _perform_login(session_obj, login_spec, url)
            except Exception as exc:  # noqa: BLE001
                log.warning("scripted login failed: %s", exc)

        state = {
            "run_id": str(run_id),
            "workspace_id": str(workspace_id),
            "url": url,
            "context": context
            + (
                "\n\nWorkspace knowledge (customer-provided, authoritative):\n"
                + "\n".join(f"- [{k.kind}] {k.title}: {k.body}" for k in knowledge[:20])
                if knowledge
                else ""
            ),
            "role_or_state": role_or_state,
            "max_cases": max_cases,
            "product": product,
            "device_viewport": device_viewport or {},
            "device_name": str(device.get("name") or ""),
            "planner_model": llm_cfg["planner_model"],
            "healer_model": llm_cfg["healer_model"],
            "llm_api_key": llm_api_key,
            "llm_provider": llm_cfg["provider"],
            "llm_base_url": llm_cfg["base_url"] if llm_cfg["provider"] in ("ollama", "custom") else "",
            "llm_enabled": bool(llm_cfg["configured"]),
            "changed_paths": [
                path
                for path in (config.get("changed_paths") or [])
                if not any(
                    str(path).startswith(skip)
                    for skip in (ws_settings.get("skip_paths") or [])
                    if skip
                )
            ],
            "depth": int(config.get("depth") or 1),
            "max_pages": int(config.get("max_pages") or 3),
            "lighthouse": bool(config.get("lighthouse", True)),
            "external_cases": config.get("cases") or config.get("external_cases") or [],
            "include_generated_cases": bool(config.get("include_generated_cases", False)),
            "pr_risk": assess_pr_risk(config) if product == "pr" else None,
            "code_review": holder.get("code_review") if product == "pr" else None,
            "changed_files": [
                str(path) for path in (config.get("changed_files") or config.get("diff_paths") or []) if str(path).strip()
            ],
            "deleted_files": [
                str(path)
                for path in (config.get("deleted_files") or config.get("deleted_paths") or [])
                if str(path).strip()
            ],
            "selection_config": {
                key: config.get(key)
                for key in ("smart_selection", "smart_test_selection", "always_run_tags", "always_run_cases")
                if key in config
            },
            "session": session_obj,
            "page": None,
            "shots_dir": str(shots_dir),
            "run_dir": str(run_dir),
            "holder": holder,
            "current_idx": 0,
            "heal_attempts": 0,
            "last_error": "",
        }

        final = await asyncio.wait_for(
            zentriq_graph.ainvoke(state, config={"recursion_limit": 400}),
            timeout=timeout_sec,
        )
        plan = final.get("plan") or holder.get("plan")
        elapsed = time.perf_counter() - started
        holder["elapsed_sec"] = round(elapsed, 2)
        holder["usage"]["plan_ms"] = holder.get("plan_ms")

        if plan is not None:
            await _persist_plan(run_id, plan)
        await _finish_run(
            run_id,
            status="COMPLETED",
            plan=plan,
            usage={
                **holder.get("usage", {}),
                "plan_ms": holder.get("plan_ms"),
                "llm_key": llm_cfg["key_source"],
                "llm_provider": llm_cfg["provider"],
            },
            elapsed=elapsed,
            artifact_dir=str(run_dir),
            security=_security_summary(guard, holder),
            code_review=holder.get("code_review"),
        )

        counts = plan.counts() if plan else {}
        await bus.emit(
            str(run_id),
            "run_completed",
            phase="done",
            message=(
                f"Audit complete in {elapsed:.1f}s — "
                f"{counts.get('PASS', 0)} passed, {counts.get('FAIL', 0)} failed, "
                f"{counts.get('BLOCKED', 0)} blocked"
            ),
            payload={
                "counts": counts,
                "elapsed_sec": round(elapsed, 2),
                "tokens_in": holder["usage"].get("tokens_in", 0),
                "tokens_out": holder["usage"].get("tokens_out", 0),
                "cost_usd": holder["usage"].get("cost_usd", 0.0),
                "plan": plan.model_dump(mode="json") if plan else None,
            },
        )
    except TimeoutError:
        elapsed = time.perf_counter() - started
        plan = holder.get("plan")
        if plan is not None:
            await _persist_plan(run_id, plan)
        await _finish_run(
            run_id,
            status="FAILED",
            plan=plan,
            usage=holder.get("usage", {}),
            elapsed=elapsed,
            error=f"Run exceeded {timeout_sec:.0f}s budget",
            artifact_dir=str(run_dir),
            security=_security_summary(guard, holder),
            code_review=holder.get("code_review"),
        )
        await bus.emit(
            str(run_id),
            "run_failed",
            phase="done",
            message=f"Run timed out after {timeout_sec:.0f}s",
            payload={"error": "timeout"},
        )
    except Exception as exc:  # noqa: BLE001
        elapsed = time.perf_counter() - started
        plan = holder.get("plan")
        if plan is not None:
            try:
                await _persist_plan(run_id, plan)
            except Exception:
                pass
        await _finish_run(
            run_id,
            status="FAILED",
            plan=plan,
            usage=holder.get("usage", {}),
            elapsed=elapsed,
            error=redact_obj(f"{type(exc).__name__}: {exc}")[:2000],
            artifact_dir=str(run_dir),
            security=_security_summary(guard, holder),
            code_review=holder.get("code_review"),
        )
        log.exception("Run %s failed", run_id)
        await bus.emit(
            str(run_id),
            "run_failed",
            phase="done",
            message=f"{type(exc).__name__}: {exc}"[:400],
            payload={"error": str(exc)[:1000]},
        )
    finally:
        if session_obj is not None:
            await session_obj.close()


class RunQueue:
    def __init__(self) -> None:
        self._queue: asyncio.Queue[uuid.UUID] = asyncio.Queue()
        self._workers: list[asyncio.Task] = []
        self._stopping = False

    async def start(self) -> None:
        settings = get_settings()
        await ensure_bootstrap()
        stale = await fail_stale_runs()
        if stale:
            log.warning("Marked %s interrupted runs as FAILED", stale)
        self._scheduler = asyncio.create_task(self._schedule_loop())
        self._retention = asyncio.create_task(self._retention_loop())
        for i in range(max(1, settings.zentriq_max_concurrency)):
            self._workers.append(asyncio.create_task(self._worker(i)))
        log.info("Run queue started with %s workers", len(self._workers))

    async def stop(self) -> None:
        self._stopping = True
        for worker in self._workers:
            worker.cancel()
        for worker in self._workers:
            try:
                await worker
            except (asyncio.CancelledError, Exception):
                pass
        self._workers.clear()
        scheduler = getattr(self, "_scheduler", None)
        if scheduler is not None:
            scheduler.cancel()
            try:
                await scheduler
            except (asyncio.CancelledError, Exception):
                pass
        retention = getattr(self, "_retention", None)
        if retention is not None:
            retention.cancel()
            try:
                await retention
            except (asyncio.CancelledError, Exception):
                pass

    async def enqueue(self, run_id: uuid.UUID) -> None:
        await self._queue.put(run_id)

    async def _schedule_loop(self) -> None:
        while not self._stopping:
            try:
                await self._run_due_schedules()
            except Exception as exc:  # noqa: BLE001
                log.warning("scheduler tick failed: %s", exc)
            await asyncio.sleep(20)

    async def _retention_loop(self) -> None:
        while not self._stopping:
            try:
                result = await run_retention_cleanup()
                if result.get("deleted_files") or result.get("deleted_history_rows") or result.get("deleted_run_dirs"):
                    log.info("retention cleanup: %s", result)
            except Exception as exc:  # noqa: BLE001
                log.warning("retention cleanup failed: %s", exc)
            await asyncio.sleep(retention_loop_interval())

    async def _run_due_schedules(self) -> None:
        now = datetime.now(UTC)
        async with get_session() as session:
            due = (
                await session.execute(
                    select(Schedule).where(Schedule.enabled.is_(True), Schedule.next_run_at <= now)
                )
            ).scalars().all()
            ids = [item.id for item in due]
            await session.commit()
        for schedule_id in ids:
            async with get_session() as session:
                schedule = await session.get(Schedule, schedule_id)
                if schedule is None or not schedule.enabled:
                    continue
                workspace = await session.get(Workspace, schedule.workspace_id)
                if workspace is None:
                    continue
                schedule_config = dict(schedule.config or {})
                schedule_config.setdefault("triggered_by", "schedule")
                request = CreateRunRequest(
                    url=schedule.url,
                    product=schedule.product,  # type: ignore[arg-type]
                    max_cases=int(schedule_config.get("max_cases") or 10),
                    context=str(schedule_config.get("context") or ""),
                    config=schedule_config,
                )
                try:
                    run = await create_run_record(workspace, request)
                except RunConflict:
                    schedule.next_run_at = now + timedelta(minutes=5)
                    await session.commit()
                    continue
                except Exception as exc:  # noqa: BLE001
                    log.warning("scheduled run failed for %s: %s", schedule.id, exc)
                    schedule.next_run_at = now + timedelta(minutes=schedule.interval_minutes)
                    await session.commit()
                    continue
                schedule.last_run_at = now
                schedule.last_run_id = run.id
                schedule.next_run_at = now + timedelta(minutes=schedule.interval_minutes)
                await session.commit()
            await self._queue.put(run.id)

    async def _worker(self, index: int) -> None:
        while not self._stopping:
            try:
                run_id = await self._queue.get()
            except asyncio.CancelledError:
                return
            try:
                await process_run(run_id)
            except asyncio.CancelledError:
                return
            except Exception:  # noqa: BLE001
                log.exception("Worker %s crashed on run %s", index, run_id)
            finally:
                self._queue.task_done()

    @property
    def pending(self) -> int:
        return self._queue.qsize()

    @property
    def workers(self) -> int:
        return len(self._workers)


run_queue = RunQueue()


async def run_now(run_id: uuid.UUID) -> None:
    """Synchronous execution path used by the CLI and MCP server."""
    await process_run(run_id)


async def get_active_api_key_workspace(raw_key: str) -> Workspace | None:
    from .models import ApiKey
    from .security import hash_api_key

    async with get_session() as session:
        key = await session.scalar(select(ApiKey).where(ApiKey.key_hash == hash_api_key(raw_key)))
        if key is None or key.revoked:
            return None
        return await session.get(Workspace, key.workspace_id)


async def run_http_product(
    run_id: uuid.UUID, url: str, product: str, config: dict, headers: dict | None = None
) -> None:
    """API and voice products: build a plan, execute over HTTP, export the same artifacts."""
    from .product_runner import (
        build_api_plan,
        build_voice_plan,
        execute_api,
        execute_voice,
        execute_voice_audio,
    )
    from .reporter import generate_report
    from .scaffolder import export_bundle

    settings = get_settings()
    started = time.perf_counter()
    run_dir = settings.runs_dir / str(run_id)
    run_dir.mkdir(parents=True, exist_ok=True)

    await bus.emit(
        str(run_id),
        "run_started",
        phase="init",
        message=f"{product} audit started for {url}",
        payload={"url": url, "product": product},
    )
    try:
        plan = build_voice_plan(url, config) if product == "voice" else build_api_plan(url, config)
        await bus.emit(
            str(run_id),
            "plan",
            phase="plan",
            message=f"{len(plan.test_cases)} {product} checks prepared",
            payload={
                "summary": plan.application_summary,
                "risk_areas": plan.risk_areas,
                "product": plan.product,
                "target_url": plan.target_url,
                "role_or_state": plan.role_or_state,
                "device_name": plan.device_name,
                "viewport": plan.viewport,
                "counts": plan.counts(),
                "used_llm": False,
                "model": None,
                "cases": [tc.model_dump(mode="json") for tc in plan.test_cases],
            },
        )
        audio_config = config.get("audio") or {}
        if product == "voice" and audio_config.get("enabled"):
            plan = await execute_voice_audio(plan, headers, audio_config)
        elif product == "voice":
            plan = await execute_voice(plan, headers)
        else:
            plan = await execute_api(plan, headers)
        for tc in plan.test_cases:
            await bus.emit(
                str(run_id),
                "case_end",
                phase="execute",
                message=f"{tc.id} {tc.status} — {tc.actual_result[:160]}",
                payload={
                    "case_id": tc.id,
                    "priority": tc.priority,
                    "status": tc.status,
                    "title": tc.title,
                    "actual_result": tc.actual_result[:600],
                    "counts": plan.counts(),
                },
            )

        elapsed = time.perf_counter() - started
        usage = {"tokens_in": 0, "tokens_out": 0, "cost_usd": 0.0, "via": "http"}
        await _persist_plan(run_id, plan)
        await _finish_run(
            run_id, status="COMPLETED", plan=plan, usage=usage, elapsed=elapsed, artifact_dir=str(run_dir)
        )

        meta = {
            "model": None,
            "via": "http",
            "elapsed_sec": round(elapsed, 2),
            "tokens_in": 0,
            "tokens_out": 0,
            "cost_usd": 0.0,
            "generated_at": datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC"),
        }
        report = run_dir / "zentriq_report.xlsx"
        generate_report(plan, report, meta=meta, snapshot={})
        export_bundle(plan, run_dir, meta=meta)
        (run_dir / "test_plan.json").write_text(plan.model_dump_json(indent=2), encoding="utf-8")
        zip_path = Path(shutil.make_archive(str(settings.runs_dir / f"zentriq_{run_id}"), "zip", root_dir=str(run_dir)))
        await bus.emit(
            str(run_id),
            "artifacts",
            phase="report",
            message="Deliverables ready",
            payload={"report": report.name, "bundle": zip_path.name},
        )
        counts = plan.counts()
        await bus.emit(
            str(run_id),
            "run_completed",
            phase="done",
            message=(
                f"Audit complete in {elapsed:.1f}s — {counts.get('PASS', 0)} passed, "
                f"{counts.get('FAIL', 0)} failed"
            ),
            payload={
                "counts": counts,
                "elapsed_sec": round(elapsed, 2),
                "tokens_in": 0,
                "tokens_out": 0,
                "cost_usd": 0.0,
                "plan": plan.model_dump(mode="json"),
            },
        )
    except Exception as exc:  # noqa: BLE001
        elapsed = time.perf_counter() - started
        await _finish_run(
            run_id,
            status="FAILED",
            plan=None,
            usage={},
            elapsed=elapsed,
            error=f"{type(exc).__name__}: {exc}"[:2000],
            artifact_dir=str(run_dir),
        )
        await bus.emit(
            str(run_id),
            "run_failed",
            phase="done",
            message=f"{type(exc).__name__}: {exc}"[:400],
            payload={"error": str(exc)[:1000]},
        )


async def file_run_issues(
    run: Run,
    plan: TestPlan,
    *,
    repo: str | None = None,
    limit: int = 5,
) -> dict:
    """File one GitHub issue per failed case. Opt-in via config.file_issues or the MCP tool."""
    token = get_settings().github_token.strip()
    config = run.config or {}
    target = (repo or str(config.get("repo") or "")).strip()
    if not token:
        return {"filed": 0, "skipped": "GITHUB_TOKEN is not configured"}
    if not target:
        return {"filed": 0, "skipped": "No repo configured on the run"}
    failures = [c for c in plan.test_cases if c.status == "FAIL"]
    if not failures:
        return {"filed": 0, "skipped": "No failed cases to file"}
    counts = plan.counts()
    created: list[dict] = []
    errors: list[str] = []
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    async with httpx.AsyncClient(timeout=20.0) as client:
        for tc in failures[: max(1, min(limit, 10))]:
            body = (
                f"## {tc.id} · {tc.priority} · {tc.title}\n\n"
                f"- **Run:** `{run.id}`\n"
                f"- **Target:** {plan.target_url}\n"
                f"- **Status:** {counts.get('PASS', 0)} passed, {counts.get('FAIL', 0)} failed, "
                f"{counts.get('BLOCKED', 0)} blocked\n"
                f"- **Expected:** {tc.expected_result}\n"
                f"- **Observed:** {tc.actual_result}\n\n"
                "### Steps\n\n"
                + "\n".join(f"{i}. {step}" for i, step in enumerate(tc.steps, start=1))
                + "\n\nReproduce with the exported Playwright suite and the evidence bundle from the run."
            )
            try:
                resp = await client.post(
                    f"https://api.github.com/repos/{target}/issues",
                    headers=headers,
                    json={
                        "title": f"[Zentriq] {tc.id} {tc.priority}: {tc.title[:120]}",
                        "body": body,
                    },
                )
                if resp.status_code >= 400:
                    errors.append(f"{tc.id}: HTTP {resp.status_code}")
                    continue
                data = resp.json()
                created.append(
                    {
                        "case_id": tc.id,
                        "number": data.get("number"),
                        "url": data.get("html_url"),
                    }
                )
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{tc.id}: {type(exc).__name__}")
    return {"filed": len(created), "issues": created, "errors": errors[:5]}


async def _maybe_comment(run: Run, plan: TestPlan) -> None:
    from . import github_app

    config = run.config or {}
    repo = str(config.get("repo") or "").strip()
    number = config.get("pr_number") or 0
    if not repo or not number:
        return
    token = await github_app.repo_token(repo)
    async with get_session() as session:
        workspace = await session.get(Workspace, run.workspace_id)
        mode = str((workspace.settings or {}).get("comment_mode") or "summary")
    if mode == "off" or not token:
        return
    counts = plan.counts()
    fails = [c for c in plan.test_cases if c.status == "FAIL"][:5]
    cr_now = (run.stats or {}).get("code_review") or {}
    code_blocked = (
        (run.stats or {}).get("gate") == "BLOCKED"
        and isinstance(cr_now.get("gate"), dict)
        and cr_now["gate"].get("code_gate") == "BLOCKED"
    )
    if mode == "failures" and not fails and not code_blocked:
        return
    marker = "<!-- zentriq-pr-report -->" if plan.product == "pr" else "<!-- zentriq-audit-report -->"
    if plan.product == "pr":
        from .pr_report import build_pr_report, format_pr_report

        report = (run.stats or {}).get("pr_report")
        if not report:
            report = build_pr_report(
                plan,
                {
                    "status": "COMPLETED",
                    "elapsed_sec": run.elapsed_sec,
                    "tokens_in": run.tokens_in,
                    "tokens_out": run.tokens_out,
                    "cost_usd": run.cost_usd,
                },
                (run.config or {}).get("changed_paths"),
                pr_risk=(run.stats or {}).get("pr_risk") or plan.pr_risk,
                comparison=(run.stats or {}).get("comparison"),
                code_review=(run.stats or {}).get("code_review"),
            )
        body = format_pr_report(report) + f"\n\nFull report: run `{run.id}` in the Zentriq console."
    else:
        rows = "\n".join(f"| {c.id} | {c.priority} | {c.title} | {c.actual_result[:120]} |" for c in fails) or "| — | — | No failures | — |"
        body = (
            "## Zentriq audit\n\n"
            f"**{counts.get('PASS', 0)} passed · {counts.get('FAIL', 0)} failed · "
            f"{counts.get('BLOCKED', 0)} blocked**\n\n"
            "| ID | Priority | Case | Actual |\n| --- | --- | --- | --- |\n"
            f"{rows}\n\n"
            f"Full report: run `{run.id}` in the Zentriq console."
        )
    full_body = f"{marker}\n{body}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    comments_url = f"https://api.github.com/repos/{repo}/issues/{number}/comments"
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            existing_id = None
            resp = await client.get(comments_url, headers=headers, params={"per_page": 100})
            if resp.status_code < 400:
                for comment in resp.json():
                    if marker in (comment.get("body") or ""):
                        existing_id = comment.get("id")
                        break
            if existing_id:
                await client.patch(
                    f"https://api.github.com/repos/{repo}/issues/comments/{existing_id}",
                    headers=headers,
                    json={"body": full_body},
                )
            else:
                await client.post(comments_url, headers=headers, json={"body": full_body})
    except Exception:
        pass
