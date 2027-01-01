"""Shared PR regression report for the console, Markdown and GitHub comments.

The report is built only from the persisted plan, case telemetry and run meta.
Missing browser telemetry is represented as not captured, never as clean.
"""

from __future__ import annotations

from typing import Any

from .schemas import TestPlan


def _failed_request_rows(plan: TestPlan) -> tuple[bool, list[dict[str, Any]], list[dict[str, Any]]]:
    captured = False
    failed: list[dict[str, Any]] = []
    slow: list[dict[str, Any]] = []
    for tc in plan.test_cases:
        telemetry = tc.telemetry
        if telemetry.captured:
            captured = True
        for item in telemetry.failed_requests:
            status, _, url = item.partition(" ")
            failed.append(
                {
                    "case_id": tc.id,
                    "kind": "failed",
                    "status": status,
                    "method": "",
                    "url": url,
                    "duration_ms": 0,
                }
            )
        for item in telemetry.server_errors:
            status, _, url = item.partition(" ")
            failed.append(
                {
                    "case_id": tc.id,
                    "kind": "server",
                    "status": status,
                    "method": "",
                    "url": url,
                    "duration_ms": 0,
                }
            )
        for request in telemetry.slow_requests:
            slow.append(
                {
                    "case_id": tc.id,
                    "kind": "slow",
                    "status": request.status,
                    "method": request.method,
                    "url": request.url,
                    "duration_ms": request.duration_ms,
                }
            )
    seen: set[tuple[Any, ...]] = set()
    deduped: list[dict[str, Any]] = []
    for row in failed:
        key = (row["case_id"], row["kind"], row["status"], row["url"])
        if key not in seen:
            seen.add(key)
            deduped.append(row)
    return captured, deduped[:25], slow[:25]


def combined_gate(qa_gate: str | None, code_gate: str | None, gate_mode: str | None) -> str:
    """One merge gate: QA result, optionally blocked by code findings (enforce mode)."""
    qa = qa_gate or "PASS"
    if (gate_mode or "shadow") == "enforce" and code_gate == "BLOCKED":
        return "BLOCKED"
    return qa


def _code_review_summary(code_review: dict[str, Any] | None) -> dict[str, Any] | None:
    if not code_review:
        return None
    from .code_review import code_gate_for

    findings = code_review.get("findings") or []
    code_gate, reasons = code_gate_for(findings)
    gate_mode = str((code_review.get("gate") or {}).get("gate_mode") or "shadow")
    counts = code_review.get("counts") or {}
    return {
        "status": code_review.get("status", "skipped"),
        "reason": code_review.get("reason", ""),
        "code_gate": code_gate,
        "gate_mode": gate_mode,
        "reasons": reasons,
        "counts": counts,
        "top_findings": findings[:20],
    }


def build_pr_report(
    plan: TestPlan,
    meta: dict | None = None,
    changed_paths: list[str] | None = None,
    *,
    pr_risk: Any = None,
    comparison: dict[str, Any] | None = None,
    code_review: dict[str, Any] | None = None,
) -> dict[str, Any]:
    meta = meta or {}
    counts = plan.counts()
    failures = [tc for tc in plan.test_cases if tc.status == "FAIL"]
    p0p1 = [tc for tc in failures if tc.priority in ("P0", "P1")]
    run_status = str(meta.get("status") or "COMPLETED")
    if run_status not in ("COMPLETED",):
        status = "Blocked"
        tone = "warning"
    elif failures:
        status = "Regressions Found"
        tone = "fail" if p0p1 else "warning"
    else:
        status = "No Regressions"
        tone = "pass"
    qa_gate = "BLOCKED" if p0p1 else "PASS"
    cr_summary = _code_review_summary(code_review)
    gate = combined_gate(qa_gate, cr_summary["code_gate"] if cr_summary else None, cr_summary["gate_mode"] if cr_summary else "shadow")
    captured, failed_requests, slow_requests = _failed_request_rows(plan)
    areas = [
        {
            "area": finding.area,
            "issue": finding.issue,
            "impact": finding.impact,
            "fix_recommendation": finding.fix_recommendation,
        }
        for finding in plan.testability_findings
    ]
    tests = {
        "total": counts.get("TOTAL", 0),
        "passed": counts.get("PASS", 0),
        "failed": counts.get("FAIL", 0),
        "blocked": counts.get("BLOCKED", 0),
        "p0_failures": sum(1 for tc in failures if tc.priority == "P0"),
        "p1_failures": sum(1 for tc in failures if tc.priority == "P1"),
        "healed": sum(1 for tc in plan.test_cases if tc.healed),
    }
    summary = (
        f"{tests['passed']} passed, {tests['failed']} failed, {tests['blocked']} blocked "
        f"across {tests['total']} cases. Merge gate: {gate}."
    )
    risk_data = pr_risk.model_dump(mode="json") if hasattr(pr_risk, "model_dump") else pr_risk
    if not risk_data:
        risk_data = meta.get("pr_risk") or (plan.pr_risk.model_dump(mode="json") if plan.pr_risk else None)
    comparison_data = comparison if comparison is not None else meta.get("comparison")
    return {
        "status": status,
        "tone": tone,
        "gate": gate,
        "summary": summary,
        "application_summary": plan.application_summary,
        "areas_for_improvement": areas,
        "http": {"captured": captured, "failed": failed_requests, "slow": slow_requests},
        "tests": tests,
        "changed_paths": [str(path) for path in (changed_paths or [])],
        "risk": risk_data,
        "code_review": cr_summary,
        "comparison": comparison_data,
        "meta": {
            "status": run_status,
            "elapsed_sec": meta.get("elapsed_sec"),
            "tokens_in": meta.get("tokens_in", 0),
            "tokens_out": meta.get("tokens_out", 0),
            "cost_usd": meta.get("cost_usd", 0.0),
            "model": meta.get("model"),
            "via": meta.get("via"),
            "generated_at": meta.get("generated_at", ""),
        },
    }


def format_pr_report(report: dict[str, Any]) -> str:
    tests = report.get("tests") or {}
    http = report.get("http") or {}
    risk = report.get("risk") or {}
    lines = [
        "## PR regression report",
        "",
        f"**Status:** {report.get('status', 'Blocked')}",
        f"**Merge gate:** {report.get('gate', 'PASS')}",
    ]
    if report.get("changed_paths"):
        lines.append("**Changed routes:** " + ", ".join(f"`{path}`" for path in report["changed_paths"]))
    if risk:
        lines += [
            f"**Risk:** {str(risk.get('level', 'low')).title()} — {risk.get('summary', '')}",
        ]
        for signal in (risk.get("signals") or [])[:6]:
            lines.append(
                f"- `{signal.get('rule')}` · `{signal.get('path')}` · {signal.get('severity')} · "
                f"priority {signal.get('target_priority')} — {signal.get('reason')}"
            )
    lines += [
        "",
        "### Summary",
        "",
        report.get("summary", ""),
    ]
    if report.get("application_summary"):
        lines += ["", str(report["application_summary"])]
    cr = report.get("code_review") or {}
    if cr:
        lines += ["", "### Code review", ""]
        counts = cr.get("counts") or {}
        if cr.get("status") in ("skipped", "failed"):
            reason = cr.get("reason") or "unavailable"
            lines.append(f"Code review {cr.get('status')} ({reason}); browser QA results above are unaffected.")
        else:
            lines.append(
                f"**{counts.get('total', 0)} finding(s)** — code gate {cr.get('code_gate', 'PASS')} "
                f"({cr.get('gate_mode', 'shadow')} mode)"
            )
            for f in (cr.get("top_findings") or [])[:5]:
                lines.append(
                    f"- `{f.get('file')}:{f.get('line')}` [{f.get('severity')}/{f.get('category')} "
                    f"{float(f.get('confidence') or 0):.0%}] {f.get('issue', '')}"
                    + (f" Fix: {f.get('fix')}" if f.get("fix") else "")
                )
            extra = int(counts.get("total", 0)) - 5
            if extra > 0:
                lines.append(f"- …and {extra} more in `review.json`")
    comparison = report.get("comparison") or {}
    if comparison.get("available"):
        delta = comparison.get("visual_diff_pct")
        delta_text = f" Visual diff {delta}%." if delta is not None else " Visual diff unavailable."
        lines += [
            "",
            "### Baseline comparison",
            "",
            f"Baseline run `{comparison.get('baseline_run_id', 'n/a')}` ({comparison.get('baseline_url', 'n/a')}): "
            f"{comparison.get('counts', {}).get('regressions', 0)} regression(s), "
            f"{comparison.get('counts', {}).get('fixed', 0)} fixed, "
            f"{comparison.get('counts', {}).get('unchanged', 0)} unchanged.{delta_text}",
        ]
        for row in (comparison.get("regressions") or [])[:8]:
            lines.append(
                f"- Regression: `{row.get('case_id')}` {row.get('title')} — "
                f"{row.get('before_status')} → {row.get('after_status')}"
            )
        for row in (comparison.get("fixed") or [])[:8]:
            lines.append(
                f"- Fixed: `{row.get('case_id')}` {row.get('title')} — "
                f"{row.get('before_status')} → {row.get('after_status')}"
            )
    lines += ["", "### Areas for Improvement", ""]
    areas = report.get("areas_for_improvement") or []
    if areas:
        for area in areas:
            lines.append(
                f"- **{area.get('area', 'Area')}** — {area.get('issue', '')} "
                f"Impact: {area.get('impact', '')} Fix: {area.get('fix_recommendation', '')}"
            )
    else:
        lines.append("_No testability findings were recorded for this run._")
    lines += ["", "### Failed / Slow HTTP Requests", ""]
    rows = list(http.get("failed") or []) + list(http.get("slow") or [])
    if rows:
        lines += [
            "| Case | Kind | Status | Method | URL | Duration |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
        for row in rows[:25]:
            duration = f"{row.get('duration_ms', 0)}ms" if row.get("duration_ms") else "—"
            lines.append(
                f"| {row.get('case_id', '')} | {row.get('kind', '')} | {row.get('status', '')} | "
                f"{row.get('method') or '—'} | {str(row.get('url', ''))[:160]} | {duration} |"
            )
    elif http.get("captured"):
        lines.append("_No failed or slow HTTP requests were captured._")
    else:
        lines.append("_HTTP telemetry was not captured for this run._")
    lines += [
        "",
        "### Tests Run",
        "",
        "| Total | Passed | Failed | Blocked | P0 failures | P1 failures | Healed |",
        "| --- | --- | --- | --- | --- | --- | --- |",
        f"| {tests.get('total', 0)} | {tests.get('passed', 0)} | {tests.get('failed', 0)} | "
        f"{tests.get('blocked', 0)} | {tests.get('p0_failures', 0)} | {tests.get('p1_failures', 0)} | "
        f"{tests.get('healed', 0)} |",
    ]
    changed = report.get("changed_paths") or []
    if changed:
        lines += ["", "Changed routes: " + ", ".join(f"`{path}`" for path in changed)]
    return "\n".join(lines)
