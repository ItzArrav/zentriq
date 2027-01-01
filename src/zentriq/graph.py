"""LangGraph orchestration: crawl -> RAG -> plan -> execute -> bounded heal -> report."""

from __future__ import annotations

import shutil
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph

from .agents import plan_tests, propose_heal
from .code_review import finding_hints, missing_coverage_cases, promote_cases_for_findings
from .config import get_settings
from .crawler import capture_pages, capture_snapshot
from .db import get_session
from .events import bus
from .executor import attempt_case, capture_case, finalize_failure, live_elements
from .guardrails import count_redactions, redact_obj, sanitize_model, scan_injection
from .lighthouse import run_lighthouse
from .models import Run
from .optimizer import (
    build_optimization_report,
    match_defects,
    normalize_external_cases,
    refine_optimization_report,
)
from .pr_risk import apply_pr_risk
from .rag import retrieve_memories
from .reporter import generate_report
from .scaffolder import export_bundle
from .schemas import PrRiskAssessment, TestCase, TestPlan
from .security import is_safe_label
from .site_audit import build_site_audit
from .stability import load_plan_stability
from .test_selector import select_impacted_cases

PRIORITY_PLAN = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}


class QAState(TypedDict, total=False):
    run_id: str
    workspace_id: str
    url: str
    context: str
    role_or_state: str
    max_cases: int
    product: str
    device_viewport: dict
    device_name: str
    planner_model: str | None
    healer_model: str | None
    llm_api_key: str
    llm_provider: str
    llm_base_url: str
    llm_enabled: bool
    changed_paths: list[str]
    changed_files: list[str]
    deleted_files: list[str]
    selection_config: dict
    external_cases: list[dict]
    include_generated_cases: bool
    pr_risk: Any
    code_review: Any
    depth: int
    max_pages: int
    session: Any
    page: Any
    shots_dir: Any
    run_dir: Any
    holder: dict
    snapshot: dict
    plan: TestPlan
    queue: list[TestCase]
    current_idx: int
    heal_attempts: int
    last_error: str
    rag_history: list[str]
    artifacts: dict


def _counts(plan: TestPlan | None) -> dict[str, int]:
    if plan is None:
        return {"PASS": 0, "FAIL": 0, "BLOCKED": 0, "NOT_RUN": 0, "TOTAL": 0}
    return plan.counts()


def _add_usage(holder: dict, usage: dict) -> None:
    agg = holder.setdefault("usage", {"tokens_in": 0, "tokens_out": 0, "cost_usd": 0.0, "via": "deterministic"})
    agg["tokens_in"] += int(usage.get("tokens_in") or 0)
    agg["tokens_out"] += int(usage.get("tokens_out") or 0)
    agg["cost_usd"] = float(agg.get("cost_usd") or 0.0) + float(usage.get("cost_usd") or 0.0)
    if usage.get("via") and usage["via"] != "deterministic":
        agg["via"] = usage["via"]
    if usage.get("model"):
        agg["model"] = usage["model"]
    if usage.get("error"):
        agg["error"] = usage["error"]


async def crawl_node(state: QAState) -> dict:
    rid = state["run_id"]
    await bus.emit(rid, "phase", phase="crawl", message=f"Loading {state['url']} in headless Chromium")
    settings = get_settings()
    shot = Path(state["shots_dir"]) / "landing.png"
    depth = int(state.get("depth") or 1)
    max_pages = max(2, int(state.get("max_pages") or 3))
    try:
        if depth >= 2:
            snapshot = await capture_pages(
                state["session"],
                state["url"],
                max_pages=max_pages,
                depth=depth,
                shot_path=shot,
            )
        else:
            snapshot = await capture_snapshot(state["session"], state["url"], shot_path=shot)
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(f"Crawl failed: {type(exc).__name__}: {exc}") from exc

    # Untrusted page content: scan for prompt-injection phrases, redact secrets
    # before it reaches the LLM, events/SSE or Postgres, then keep bounded data.
    raw_snapshot = snapshot
    injection_hits = scan_injection(raw_snapshot)
    redactions = count_redactions(raw_snapshot)
    holder_security = state.get("holder", {}).setdefault("security", {})
    holder_security["injection_attempts"] = int(holder_security.get("injection_attempts") or 0) + len(
        injection_hits
    )
    samples = list(holder_security.get("injection_samples") or [])
    for hit in injection_hits[:5]:
        if hit not in samples and len(samples) < 10:
            samples.append(hit[:200])
    holder_security["injection_samples"] = samples
    holder_security["secrets_redacted"] = int(holder_security.get("secrets_redacted") or 0) + redactions
    snapshot = redact_obj(raw_snapshot)
    if injection_hits:
        await bus.emit(
            rid,
            "security_alert",
            phase="crawl",
            message=(
                f"Untrusted page content contained {len(injection_hits)} prompt-injection-like phrase(s); "
                "treated as data only and never executed."
            ),
            payload={"injection_attempts": len(injection_hits), "samples": samples[:5]},
        )

    if state.get("lighthouse", True):
        try:
            lh = await run_lighthouse(
                state["url"], timeout=float(getattr(settings, "zentriq_lighthouse_timeout_sec", 40))
            )
            snapshot["lighthouse"] = lh.model_dump(mode="json")
            await bus.emit(
                rid,
                "phase",
                phase="crawl",
                message=(
                    "Lighthouse mobile scores: "
                    + ", ".join(f"{k} {v:.0f}" for k, v in lh.scores.items())
                    if lh.available
                    else f"Lighthouse trace skipped: {lh.error[:160]}"
                ),
            )
        except Exception as exc:  # noqa: BLE001
            snapshot["lighthouse"] = {
                "available": False,
                "error": f"{type(exc).__name__}: {exc}"[:300],
            }

    await bus.emit(
        rid,
        "snapshot",
        phase="crawl",
        message=(
            f"{snapshot.get('title', '')[:80]} — {len(snapshot.get('elements', []))} interactive elements, "
            f"{len(snapshot.get('console_errors', []))} console errors, "
            f"{len(snapshot.get('failed_requests', []))} failed requests"
        ),
        payload={
            "title": snapshot.get("title"),
            "elements": len(snapshot.get("elements", [])),
            "console_errors": len(snapshot.get("console_errors", [])),
            "page_errors": len(snapshot.get("page_errors", [])),
            "failed_requests": len(snapshot.get("failed_requests", [])),
            "load_ms": snapshot.get("load_ms"),
            "a11y": snapshot.get("a11y", {}),
            "lighthouse": {
                "available": bool((snapshot.get("lighthouse") or {}).get("available")),
                "scores": (snapshot.get("lighthouse") or {}).get("scores") or {},
            },
            "site_pages": len(snapshot.get("site_pages", [])),
            "settings": {"max_elements": settings.zentriq_max_elements},
        },
    )
    return {"snapshot": snapshot}


async def rag_node(state: QAState) -> dict:
    rid = state["run_id"]
    host = ""
    try:
        from urllib.parse import urlparse

        host = urlparse(state["url"]).hostname or ""
    except Exception:
        pass

    query = f"{state['url']} {state.get('snapshot', {}).get('title', '')} {state['context']}"
    try:
        async with get_session() as session:
            history = await retrieve_memories(
                session, uuid.UUID(state["workspace_id"]), query, domain=host or None, top_k=6
            )
            if not history:
                history = await retrieve_memories(
                    session, uuid.UUID(state["workspace_id"]), query, top_k=4
                )
    except Exception as exc:  # noqa: BLE001
        history = []
        await bus.emit(rid, "warning", phase="rag", message=f"RAG lookup skipped: {type(exc).__name__}")

    hits = scan_injection(history)
    if hits:
        holder_security = state.get("holder", {}).setdefault("security", {})
        holder_security["injection_attempts"] = int(holder_security.get("injection_attempts") or 0) + len(hits)
        samples = list(holder_security.get("injection_samples") or [])
        for hit in hits[:5]:
            if hit not in samples and len(samples) < 10:
                samples.append(hit[:200])
        holder_security["injection_samples"] = samples
    await bus.emit(
        rid,
        "rag",
        phase="rag",
        message=f"Retrieved {len(history)} historical defect/heal memories for grounding",
        payload={"memories": history[:6]},
    )
    return {"rag_history": history}


async def plan_node(state: QAState) -> dict:
    rid = state["run_id"]
    await bus.emit(rid, "phase", phase="plan", message="Designing risk-based test matrix (P0-P3)")
    started = time.perf_counter()
    cr_report = state.get("code_review") if isinstance(state.get("code_review"), dict) else None
    cr_hints = finding_hints(cr_report) if cr_report else []
    raw_external = state.get("external_cases") or []
    external_cases = normalize_external_cases(raw_external, state.get("snapshot") or {}, state["url"])
    if external_cases:
        if state.get("include_generated_cases"):
            plan, usage, used_llm = await plan_tests(
                state["snapshot"],
                context=state["context"],
                role_or_state=state["role_or_state"],
                rag_history=state.get("rag_history", []),
                max_cases=state["max_cases"],
                model=state.get("planner_model"),
                product=state.get("product", "web"),
                changed_paths=state.get("changed_paths", []),
                llm_api_key=state.get("llm_api_key") or None,
                llm_provider=state.get("llm_provider") or None,
                llm_base_url=state.get("llm_base_url") or None,
                viewport=state.get("device_viewport") or None,
                device_name=state.get("device_name") or "",
                code_finding_hints=cr_hints or None,
            )
            external_ids = {case.id for case in external_cases}
            generated = [case for case in plan.test_cases if case.id not in external_ids]
            plan.test_cases = external_cases + generated
            plan.application_summary = (
                f"{len(external_cases)} imported case(s) and {len(generated)} planned case(s) for "
                f"'{state.get('snapshot', {}).get('title') or state['url']}'. "
                + (plan.application_summary or "")
            ).strip()
        else:
            from .agents import fallback_plan

            plan = fallback_plan(
                state.get("snapshot") or {},
                role_or_state=state.get("role_or_state") or "guest",
                context=state.get("context") or "",
                viewport=state.get("device_viewport") or None,
            )
            plan.test_cases = external_cases
            title = state.get("snapshot", {}).get("title") or state["url"]
            plan.application_summary = (
                f"Imported {len(external_cases)} existing test case(s) for '{title}' and executed them first."
            )
            plan.risk_areas = list(dict.fromkeys([*(plan.risk_areas or []), "Imported regression coverage"]))
            usage = {"tokens_in": 0, "tokens_out": 0, "cost_usd": 0.0, "via": "deterministic"}
            used_llm = False
    else:
        plan, usage, used_llm = await plan_tests(
            state["snapshot"],
            context=state["context"],
            role_or_state=state["role_or_state"],
            rag_history=state.get("rag_history", []),
            max_cases=state["max_cases"],
            model=state.get("planner_model"),
            product=state.get("product", "web"),
            changed_paths=state.get("changed_paths", []),
            llm_api_key=state.get("llm_api_key") or None,
            llm_provider=state.get("llm_provider") or None,
            llm_base_url=state.get("llm_base_url") or None,
            viewport=state.get("device_viewport") or None,
            device_name=state.get("device_name") or "",
            code_finding_hints=cr_hints or None,
        )
    plan.product = state.get("product", "web")  # type: ignore[assignment]
    device_vp = state.get("device_viewport") or {}
    if state.get("product") == "mobile" or (device_vp.get("width") and device_vp.get("height")):
        plan.viewport = {
            "width": int(device_vp.get("width") or 390),
            "height": int(device_vp.get("height") or 844),
        }
    if state.get("device_name"):
        plan.device_name = str(state.get("device_name") or "")[:80]
    plan.site_audit = build_site_audit(state.get("snapshot", {}))
    pr_risk_raw = state.get("pr_risk")
    if pr_risk_raw:
        pr_risk = (
            pr_risk_raw
            if not isinstance(pr_risk_raw, dict)
            else PrRiskAssessment.model_validate(pr_risk_raw)
        )
        plan.pr_risk = pr_risk
        apply_pr_risk(plan.test_cases, pr_risk)
    cr_cases: list = []
    if cr_report and cr_report.get("findings"):
        promote_cases_for_findings(plan.test_cases, cr_report)
        cr_cases = missing_coverage_cases(cr_report, state["url"])
        if cr_cases:
            plan.test_cases = cr_cases + plan.test_cases
    match_defects(plan.test_cases, state.get("rag_history") or [])
    selection = select_impacted_cases(
        plan,
        changed_paths=state.get("changed_paths") or [],
        changed_files=state.get("changed_files") or [],
        deleted_files=state.get("deleted_files") or [],
        config=state.get("selection_config") or {},
    )
    if selection.mode == "smart" or state.get("changed_paths") or state.get("changed_files"):
        plan.test_selection = selection
    if cr_cases:
        for case in cr_cases:
            case.selected = True
        cr_ids = {id(c) for c in cr_cases}
        plan.test_cases = cr_cases + [c for c in plan.test_cases if id(c) not in cr_ids]
    plan.site_map = [
        {
            "url": page.get("url", ""),
            "title": (page.get("title") or "")[:120],
            "level": int(page.get("level") or 2),
        }
        for page in state.get("snapshot", {}).get("site_pages", [])
    ]
    # Keep raw cases for execution, but never persist or broadcast raw secrets
    # copied from imported cases/LLM. Persisted/emitted copies are sanitized.
    safe_plan = sanitize_model(plan)
    _add_usage(state["holder"], usage)
    state["holder"]["plan"] = plan
    state["holder"]["planner_used_llm"] = used_llm
    state["holder"]["plan_ms"] = int((time.perf_counter() - started) * 1000)

    queue_limit = max(int(state["max_cases"]), min(len(external_cases), 50)) if external_cases else state["max_cases"]
    selected_cases = [case for case in plan.test_cases if case.selected]
    queue = selected_cases[: min(max(queue_limit, 1), 50)]
    if plan.test_cases and not queue:
        queue = plan.test_cases[:1]

    await bus.emit(
        rid,
        "plan",
        phase="plan",
        message=(
            f"{len(external_cases)} imported + {max(0, len(safe_plan.test_cases) - len(external_cases))} generated case(s) "
            f"({'LLM planner' if used_llm else 'deterministic fallback'}) — {len(queue)} queued for execution"
            if external_cases
            else f"{len(safe_plan.test_cases)} cases generated ({'LLM planner' if used_llm else 'deterministic fallback'}) — {len(queue)} queued for execution"
        ),
        payload={
            "summary": safe_plan.application_summary,
            "risk_areas": safe_plan.risk_areas,
            "product": safe_plan.product,
            "target_url": safe_plan.target_url,
            "role_or_state": safe_plan.role_or_state,
            "device_name": safe_plan.device_name,
            "viewport": safe_plan.viewport,
            "testability_findings": [f.model_dump(mode="json") for f in safe_plan.testability_findings],
            "telemetry_triage": [t.model_dump(mode="json") for t in safe_plan.telemetry_triage],
            "site_audit": safe_plan.site_audit.model_dump(mode="json") if safe_plan.site_audit else None,
            "pr_risk": safe_plan.pr_risk.model_dump(mode="json") if safe_plan.pr_risk else None,
            "external_cases": len(external_cases),
            "test_selection": safe_plan.test_selection.model_dump(mode="json") if safe_plan.test_selection else None,
            "counts": _counts(safe_plan),
            "queued": len(queue),
            "used_llm": used_llm,
            "model": usage.get("model"),
            "planner_error": usage.get("error"),
            "cases": [tc.model_dump(mode="json") for tc in safe_plan.test_cases],
            "counts_by_priority": {
                p: sum(1 for c in safe_plan.test_cases if c.priority == p) for p in ("P0", "P1", "P2", "P3")
            },
        },
    )

    # Persist the plan early so the UI can render it while execution continues.
    try:
        async with get_session() as session:
            run = await session.get(Run, uuid.UUID(rid))
            if run is not None:
                run.plan = safe_plan.model_dump(mode="json")
                run.status = "RUNNING"
                await session.commit()
    except Exception:
        pass

    return {"plan": plan, "queue": queue, "current_idx": 0, "heal_attempts": 0, "last_error": ""}


async def execute_node(state: QAState) -> dict:
    rid = state["run_id"]
    queue: list[TestCase] = state["queue"]
    idx = state.get("current_idx", 0)
    tc = queue[idx]
    holder = state["holder"]

    # Fresh page per case: guarantees isolation and cancels any navigation still
    # in flight from the previous case (e.g. a slow third-party destination).
    session = state["session"]
    previous = state.get("page")
    page = None
    exc_first: Exception | None = None
    try:
        # Open the blank next page *before* closing the previous one: closing the
        # last page of a context on a heavy site could race Playwright's renderer
        # teardown and make the next new_page() fail with "Target crashed".
        page = await session.new_page()
    except Exception as exc:  # noqa: BLE001 - renderer/context crash
        exc_first = exc
        try:
            recovered = await session.recover()
            if recovered:
                page = await session.new_page()
        except Exception:
            page = None
    if previous is not None:
        try:
            await previous.close()
        except Exception:
            pass
    if page is None:
        message = (
            "Browser target crashed before this case could run"
            + (f" ({str(exc_first)[:140]})" if exc_first is not None else "")
            + "."
        )
        tc.status = "FAIL"
        tc.actual_result = message
        await bus.emit(
            rid,
            "warning",
            phase="execute",
            message=f"{tc.id}: browser recovery failed; continuing with remaining cases",
            payload={"case_id": tc.id, "error": str(exc_first or "")[:300]},
        )
        await _emit_case(rid, tc, holder, 0, "FAIL")
        return {"current_idx": idx + 1, "last_error": "", "heal_attempts": 0, "page": None}
    state["page"] = page

    await bus.emit(
        rid,
        "case_start",
        phase="execute",
        message=f"{tc.id} [{tc.priority}] {tc.title}",
        payload={"case_id": tc.id, "priority": tc.priority, "title": tc.title, "index": idx + 1, "total": len(queue)},
    )

    started = time.perf_counter()
    device_viewport = state.get("device_viewport") or None
    result = await attempt_case(page, tc, base_url=state["url"], viewport=device_viewport)
    elapsed_ms = int((time.perf_counter() - started) * 1000)
    tc.telemetry = result.telemetry
    tc.elapsed_ms = elapsed_ms
    mobile_capture = state.get("product") == "mobile" or tc.action_type in ("mobile_check", "viewport_check")

    if result.status == "PASS":
        tc.status = "PASS"
        tc.actual_result = result.actual
        await capture_case(page, tc, shots_dir=Path(state["shots_dir"]), mobile=mobile_capture, viewport=device_viewport)
        await _emit_case(rid, tc, holder, elapsed_ms, "PASS")
        return {"current_idx": idx + 1, "last_error": "", "heal_attempts": 0, "page": page}

    if result.status == "BLOCKED":
        tc.status = "BLOCKED"
        tc.actual_result = result.error
        await capture_case(page, tc, shots_dir=Path(state["shots_dir"]), mobile=mobile_capture, viewport=device_viewport)
        await _emit_case(rid, tc, holder, elapsed_ms, "BLOCKED")
        return {"current_idx": idx + 1, "last_error": "", "heal_attempts": 0, "page": page}

    # ERROR
    if state.get("heal_attempts", 0) >= 1:
        message = result.error
        if tc.healed:
            message += f" | after heal to {tc.locator_strategy}:{tc.target_locator} ({tc.heal_note})"
        await finalize_failure(page, tc, shots_dir=Path(state["shots_dir"]), message=message)
        await _emit_case(rid, tc, holder, elapsed_ms, "FAIL")
        return {"current_idx": idx + 1, "last_error": "", "heal_attempts": 0, "page": page}

    tc.retries = (tc.retries or 0) + 1
    if not tc.original_locator:
        tc.original_locator = f"{tc.locator_strategy}:{tc.target_locator}"
    await bus.emit(
        rid,
        "case_retry",
        phase="execute",
        message=f"{tc.id} failed ({result.error[:160]}) — asking healer for a patched locator",
        payload={
            "case_id": tc.id,
            "error": result.error[:400],
            "retries": tc.retries,
            "telemetry": result.telemetry.model_dump(mode="json"),
        },
    )
    return {"last_error": result.error, "heal_attempts": 0, "page": page}


async def heal_node(state: QAState) -> dict:
    rid = state["run_id"]
    queue: list[TestCase] = state["queue"]
    idx = state.get("current_idx", 0)
    tc = queue[idx]
    holder = state["holder"]

    elements = await live_elements(state["page"])
    if tc.action_type in ("fill_and_submit", "fill_only"):
        eligible = [
            el for el in elements
            if str(el.get("tag") or "").lower() in ("input", "textarea", "select")
            or str(el.get("role") or "").lower() in ("textbox", "searchbox", "combobox")
        ]
    elif tc.action_type in ("click_element", "verify_navigation"):
        eligible = [
            el for el in elements
            if str(el.get("tag") or "").lower() not in ("input", "textarea", "select")
            or str(el.get("type") or "").lower() in ("submit", "button", "checkbox", "radio")
        ]
    else:
        eligible = elements
    patch, usage = await propose_heal(
        tc,
        state.get("last_error", ""),
        eligible,
        model=state.get("healer_model"),
        llm_api_key=state.get("llm_api_key") or None,
        llm_provider=state.get("llm_provider") or None,
        llm_base_url=state.get("llm_base_url") or None,
    )
    _add_usage(holder, usage)

    healed = bool(
        patch
        and patch.can_heal
        and patch.target_locator.strip()
        and patch.target_locator.strip().lower() != tc.target_locator.strip().lower()
        and is_safe_label(patch.target_locator)
    )

    if healed:
        previous = f"{tc.locator_strategy}:{tc.target_locator}"
        tc.locator_strategy = patch.locator_strategy  # type: ignore[assignment]
        tc.target_locator = patch.target_locator
        tc.healed = True
        tc.heal_note = patch.reason
        await bus.emit(
            rid,
            "heal",
            phase="heal",
            message=f"{tc.id} self-healed {previous} -> {patch.locator_strategy}:{patch.target_locator}",
            payload={
                "case_id": tc.id,
                "previous": previous,
                "strategy": patch.locator_strategy,
                "target": patch.target_locator,
                "reason": patch.reason,
            },
        )
        return {"heal_attempts": 1, "last_error": ""}

    reason = patch.reason if patch else "no grounded alternative locator found"
    message = f"{state.get('last_error', 'step failed')} | healer: {reason}"
    await finalize_failure(
        state["page"], tc, shots_dir=Path(state["shots_dir"]), message=message
    )
    await _emit_case(rid, tc, holder, 0, "FAIL")
    return {"current_idx": idx + 1, "last_error": "", "heal_attempts": 0}


async def report_node(state: QAState) -> dict:
    rid = state["run_id"]
    plan: TestPlan = state["plan"]
    holder = state["holder"]
    run_dir = Path(state["run_dir"])
    usage = holder.get("usage", {})

    await bus.emit(rid, "phase", phase="report", message="Building Excel report, pytest suite and CI bundle")

    meta = {
        "model": usage.get("model"),
        "via": usage.get("via", "deterministic"),
        "elapsed_sec": holder.get("elapsed_sec", 0),
        "tokens_in": usage.get("tokens_in", 0),
        "tokens_out": usage.get("tokens_out", 0),
        "cost_usd": usage.get("cost_usd", 0.0),
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC"),
        "status": "COMPLETED",
        "changed_paths": state.get("changed_paths", []),
    }

    match_defects(plan.test_cases, state.get("rag_history") or [])
    stability = await load_plan_stability(state.get("workspace_id") or "", plan)
    plan.stability = stability
    opt_report, optimized_cases = build_optimization_report(
        plan,
        changed_paths=state.get("changed_paths") or [],
        snapshot=state.get("snapshot") or {},
        stability=stability,
    )
    if state.get("llm_enabled"):
        opt_report = await refine_optimization_report(
            opt_report,
            model=state.get("healer_model"),
            api_key=state.get("llm_api_key") or None,
            provider=state.get("llm_provider") or None,
            base_url=state.get("llm_base_url") or None,
        )
    plan.optimization_report = opt_report
    plan.optimized_cases = optimized_cases
    # Redact any secrets captured in runtime errors before report/DB/artifact output.
    plan = sanitize_model(plan)
    state["holder"]["plan"] = plan
    meta["pr_risk"] = plan.pr_risk.model_dump(mode="json") if plan.pr_risk else None
    meta["code_review"] = state.get("code_review") if isinstance(state.get("code_review"), dict) else None

    report_path = run_dir / "zentriq_report.xlsx"
    generate_report(plan, report_path, meta=meta, snapshot=state.get("snapshot", {}))
    export_bundle(plan, run_dir, meta=meta)
    (run_dir / "test_plan.json").write_text(plan.model_dump_json(indent=2), encoding="utf-8")

    archive = run_dir.parent / f"zentriq_{rid}"
    zip_path = Path(shutil.make_archive(str(archive), "zip", root_dir=str(run_dir)))

    artifacts = {
        "report": report_path.name,
        "bundle": zip_path.name,
        "plan_json": "test_plan.json",
        "markdown": "specs/test_plan.md",
        "pytest": "tests/test_zentriq_suite.py",
        "workflow": ".github/workflows/zentriq.yml",
    }
    if plan.test_selection is not None:
        artifacts["selection"] = "test_selection.json"
    if plan.optimization_report is not None:
        artifacts["optimization"] = "optimization_report.json"
    if plan.optimized_cases and (run_dir / "tests" / "test_zentriq_optimized.py").exists():
        artifacts["optimized_pytest"] = "tests/test_zentriq_optimized.py"

    await bus.emit(
        rid,
        "artifacts",
        phase="report",
        message="Deliverables ready: Excel report, markdown plan, pytest suite, GitHub Actions workflow, zip bundle",
        payload=artifacts,
    )
    return {"artifacts": artifacts, "plan": plan}


async def _emit_case(rid: str, tc: TestCase, holder: dict, elapsed_ms: int, status: str) -> None:
    plan: TestPlan | None = holder.get("plan")
    await bus.emit(
        rid,
        "case_end",
        phase="execute",
        message=f"{tc.id} {status} — {tc.actual_result[:180]}",
        payload={
            "case_id": tc.id,
            "priority": tc.priority,
            "category": tc.category,
            "technique": tc.technique,
            "title": tc.title,
            "status": status,
            "healed": tc.healed,
            "heal_note": tc.heal_note,
            "actual_result": tc.actual_result[:800],
            "screenshot": Path(tc.screenshot_path).name if tc.screenshot_path else None,
            "elapsed_ms": elapsed_ms,
            "retries": tc.retries,
            "origin": tc.origin,
            "route": tc.route,
            "telemetry": tc.telemetry.model_dump(mode="json"),
            "mobile": tc.mobile.model_dump(mode="json") if tc.mobile else None,
            "counts": _counts(plan),
        },
    )


def route_after_execute(state: QAState) -> Literal["heal", "execute", "report"]:
    if state.get("last_error") and state.get("heal_attempts", 0) < 1:
        return "heal"
    if state.get("current_idx", 0) >= len(state.get("queue", [])):
        return "report"
    return "execute"


def route_after_heal(state: QAState) -> Literal["execute", "report"]:
    if state.get("current_idx", 0) >= len(state.get("queue", [])):
        return "report"
    return "execute"


def build_graph():
    graph = StateGraph(QAState)
    graph.add_node("crawl", crawl_node)
    graph.add_node("rag", rag_node)
    graph.add_node("plan", plan_node)
    graph.add_node("execute", execute_node)
    graph.add_node("heal", heal_node)
    graph.add_node("report", report_node)

    graph.add_edge(START, "crawl")
    graph.add_edge("crawl", "rag")
    graph.add_edge("rag", "plan")
    graph.add_edge("plan", "execute")
    graph.add_conditional_edges(
        "execute",
        route_after_execute,
        {"heal": "heal", "execute": "execute", "report": "report"},
    )
    graph.add_conditional_edges("heal", route_after_heal, {"execute": "execute", "report": "report"})
    graph.add_edge("report", END)
    return graph.compile()


zentriq_graph = build_graph()
