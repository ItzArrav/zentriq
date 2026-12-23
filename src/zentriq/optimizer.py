"""Imported test-case normalization and deterministic suite optimization.

The optimizer never deletes or mutates user cases in place. It returns a
structured report plus a separate copy of optimized cases with priority and
locator recommendations applied.
"""

from __future__ import annotations

import json
import re
from typing import Any, get_args
from urllib.parse import urljoin, urlparse

from .config import get_settings
from .llm import LLMClient
from .schemas import (
    ActionType,
    CaseStability,
    Category,
    LocatorStrategy,
    OptimizationItem,
    OptimizationReport,
    Priority,
    TestCase,
    TestPlan,
)
from .stability import summarize_stability

VALID_ACTIONS = set(get_args(ActionType))
VALID_CATEGORIES = set(get_args(Category))
VALID_STRATEGIES = set(get_args(LocatorStrategy))
PRIORITY_ORDER = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}


def _norm(value: Any) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", str(value or "").lower()))


def _priority(value: Any) -> Priority:
    raw = str(value or "").strip().upper()
    return raw if raw in PRIORITY_ORDER else "P2"  # type: ignore[return-value]


def _min_priority(a: Priority, b: Priority) -> Priority:
    return a if PRIORITY_ORDER[a] <= PRIORITY_ORDER[b] else b


def _absolute_url(route: str, base_url: str) -> str:
    route = (route or "").strip()
    if not route:
        return ""
    if route.startswith(("http://", "https://")):
        return route
    parsed = urlparse(base_url)
    if route.startswith("/"):
        return f"{parsed.scheme}://{parsed.netloc}{route}"
    return urljoin(base_url, route)


def _find_element(target: str, elements: list[dict]) -> tuple[str, str]:
    needle = _norm(target)
    if not needle or not elements:
        return "", ""
    best: dict | None = None
    score = 0.0
    for element in elements:
        for key in ("test_id", "label", "placeholder", "name", "text", "element_id"):
            cand = _norm(element.get(key, ""))
            if not cand:
                continue
            if cand == needle:
                best = element
                score = 1.0
                break
            ratio = _similarity(needle, cand)
            if ratio > score:
                score, best = ratio, element
        if score == 1.0:
            break
    if best is None or score < 0.78:
        return "", ""
    if best.get("test_id"):
        return "test_id", str(best["test_id"])
    if best.get("label"):
        return "label", str(best["label"])
    if best.get("placeholder"):
        return "placeholder", str(best["placeholder"])
    name = str(best.get("name") or best.get("text") or "").strip()
    if name:
        return "role", name
    return "text", target


def _similarity(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    sa, sb = set(a.split()), set(b.split())
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def _infer_action(
    raw: dict[str, Any],
    *,
    target: str,
    route: str,
    title: str,
    steps: list[str],
    assertions: list[str],
) -> str:
    explicit = str(raw.get("action_type") or "").strip()
    if explicit in VALID_ACTIONS:
        return explicit
    blob = " ".join([title, " ".join(steps), " ".join(assertions)]).lower()
    if target and raw.get("test_data") and any(k in blob for k in ("fill", "enter", "submit", "type", "form")):
        return "fill_and_submit"
    if any(k in blob for k in ("tap target", "44px", "touch target", "mobile")):
        return "mobile_check"
    if any(k in blob for k in ("viewport", "overflow", "reflow", "responsive")):
        return "viewport_check"
    if any(k in blob for k in ("accessib", "aria", "axe", "wcag", "heading", "alt text")):
        return "accessibility_check"
    if route and not target:
        return "verify_navigation"
    if any(k in blob for k in ("navigate", "link", "navigation")):
        return "verify_navigation"
    if any(k in blob for k in ("validation", "empty field", "form", "required")):
        return "fill_and_submit"
    if any(k in blob for k in ("click", "button")):
        return "click_element"
    if any(k in blob for k in ("load", "smoke", "status", "page")):
        return "smoke_check"
    return "click_element" if target else ("verify_navigation" if route else "smoke_check")


def normalize_external_cases(
    raw_cases: list[dict[str, Any]] | None,
    snapshot: dict[str, Any] | None,
    base_url: str,
) -> list[TestCase]:
    """Turn imported JSON/structured cases into grounded TestCase objects."""
    if not raw_cases:
        return []
    snapshot = snapshot or {}
    elements = snapshot.get("elements") or []
    cases: list[TestCase] = []
    seen_ids: set[str] = set()
    for index, raw in enumerate(raw_cases[:50], start=1):
        if not isinstance(raw, dict):
            continue
        title = str(raw.get("title") or raw.get("name") or f"Imported case {index}").strip()[:240]
        if not title:
            continue
        priority = _priority(raw.get("priority"))
        category_raw = str(raw.get("category") or "").strip()
        category = category_raw if category_raw in VALID_CATEGORIES else "Functional"
        steps_raw = raw.get("steps") or []
        if isinstance(steps_raw, str):
            steps = [steps_raw.strip()] if steps_raw.strip() else []
        else:
            steps = [str(item).strip() for item in steps_raw if str(item).strip()]
        assertions_raw = raw.get("assertions") or raw.get("assertion") or []
        if isinstance(assertions_raw, str):
            assertions = [assertions_raw.strip()] if assertions_raw.strip() else []
        else:
            assertions = [str(item).strip() for item in assertions_raw if str(item).strip()]
        route_raw = str(raw.get("route") or raw.get("url") or raw.get("target_url") or raw.get("path") or "").strip()
        route = _absolute_url(route_raw, base_url) if route_raw else ""
        locator = str(
            raw.get("target_locator")
            or raw.get("selector")
            or raw.get("css")
            or raw.get("locator")
            or raw.get("target")
            or ""
        ).strip()[:240]
        target = locator
        strategy_raw = str(raw.get("locator_strategy") or "").strip().lower()
        action = _infer_action(raw, target=target, route=route, title=title, steps=steps, assertions=assertions)
        expected = str(raw.get("expected_result") or raw.get("expected") or "").strip()
        if not expected and assertions:
            expected = "; ".join(assertions)
        if not expected:
            if action in ("smoke_check", "verify_navigation") and route:
                expected = f"{route} loads without uncaught page errors or HTTP 5xx responses."
            elif action == "mobile_check":
                expected = "No horizontal overflow and every interactive control is at least 44px at 390x844."
            elif action == "viewport_check":
                expected = "No horizontal overflow at 390x844."
            elif action == "accessibility_check":
                expected = "Interactive controls have accessible names and a single H1."
            else:
                expected = "Action completes without uncaught page errors or HTTP 5xx responses."
        # Resolve locator strategy against the real DOM snapshot when possible.
        if action in ("smoke_check", "viewport_check", "mobile_check", "accessibility_check"):
            strategy = "none"
            target = ""
        elif strategy_raw in VALID_STRATEGIES and strategy_raw != "css":
            strategy = strategy_raw
        elif raw.get("selector") or raw.get("css") or target.startswith(("#", ".", "[", "//")):
            strategy = "css"
        elif action == "verify_navigation" and route and not target:
            strategy = "url"
            target = route
        else:
            suggested_strategy, suggested_target = _find_element(target, elements)
            if suggested_strategy:
                strategy, target = suggested_strategy, suggested_target
            else:
                strategy = "text"
        if action == "verify_navigation" and route and not target:
            strategy, target = "url", route
        if route and action == "smoke_check" and not target:
            strategy, target = "url", route
        if action == "verify_navigation" and target and strategy == "url":
            route = route or target
        case_id = str(raw.get("id") or f"EXT-{index:03d}").strip()[:40] or f"EXT-{index:03d}"
        while case_id in seen_ids:
            case_id = f"{case_id}-{len(seen_ids) + 1}"
        seen_ids.add(case_id)
        test_data_raw = raw.get("test_data")
        if isinstance(test_data_raw, (dict, list)):
            test_data = str(json.dumps(test_data_raw))
        else:
            test_data = str(test_data_raw or raw.get("data") or "")
        if route and not any(route in step or route_raw in step for step in steps):
            steps = [f"Navigate to {route}"] + steps
        if not steps:
            steps = [f"Locate {target or route or title}", "Execute the imported assertion"]
        notes = str(raw.get("automation_notes") or raw.get("notes") or "").strip()
        if not assertions and not raw.get("expected_result") and not raw.get("expected"):
            notes = (notes + " " if notes else "") + "No explicit assertion supplied"
        tags_raw = raw.get("tags") or raw.get("tag") or []
        if isinstance(tags_raw, str):
            tags = [item.strip() for item in tags_raw.split(",") if item.strip()]
        elif isinstance(tags_raw, list):
            tags = [str(item).strip() for item in tags_raw if str(item).strip()]
        else:
            tags = []
        cases.append(
            TestCase(
                id=case_id,
                priority=priority,
                category=category,  # type: ignore[arg-type]
                technique=str(raw.get("technique") or "Imported case")[:120],
                role_or_state=str(raw.get("role_or_state") or raw.get("role") or "guest")[:120],
                title=title,
                preconditions=str(raw.get("preconditions") or "")[:500],
                test_data=test_data[:2000],
                steps=steps[:20],
                action_type=action,  # type: ignore[arg-type]
                locator_strategy=strategy,  # type: ignore[arg-type]
                target_locator=target[:500],
                expected_result=expected[:600],
                automation_notes=notes[:500],
                origin="external",
                route=route,
                tags=tags[:12],
            )
        )
    return cases


STOPWORDS = {
    "page", "load", "loads", "loaded", "cleanly", "route", "routes", "title", "visible", "http",
    "https", "response", "responses", "test", "case", "check", "checks", "checkout",
    "layout", "mobile", "horizontal", "overflow", "error", "errors", "failed", "failure", "5xx",
    "valid", "validation", "action", "works", "work", "user", "guest", "click", "form", "field",
    "fields", "input", "expect", "expected", "assert", "assertions", "from", "that", "this",
    "with", "have", "should", "must", "when", "then", "and", "for", "the", "button",
}


def _memory_tokens(text: str) -> set[str]:
    return {token for token in _norm(text).split() if len(token) >= 4 and token not in STOPWORDS}


def match_defects(cases: list[TestCase], rag_history: list[str]) -> None:
    """Attach real retrieved pgvector memories that meaningfully match a case."""
    if not rag_history:
        return
    memories = [str(item).strip() for item in rag_history if str(item).strip()]
    for tc in cases:
        blob = " ".join(
            [
                tc.title,
                tc.target_locator,
                tc.route,
                tc.actual_result,
            ]
        )
        tokens = _memory_tokens(blob)
        matched: list[str] = []
        if tokens:
            for memory in memories:
                mem_tokens = _memory_tokens(memory)
                overlap = tokens & mem_tokens
                strong_token = any(len(tok) >= 8 for tok in overlap)
                if len(overlap) >= 2 or strong_token:
                    matched.append(memory[:240])
        tc.defect_matches = matched[:3]


def _route_matches(case_text: str, route: str) -> bool:
    route = (route or "").strip()
    if not route:
        return False
    if route.startswith(("http://", "https://")):
        return route in case_text
    return route in case_text or route.rstrip("/") in case_text


def _suggest_locator(tc: TestCase, elements: list[dict]) -> tuple[str, str]:
    target = (tc.target_locator or "").strip()
    if target.startswith("#"):
        ident = target[1:].split()[0].split(":")[0]
        for element in elements:
            if element.get("element_id") == ident:
                if element.get("test_id"):
                    return "test_id", str(element["test_id"])
                if element.get("label"):
                    return "label", str(element["label"])
                name = str(element.get("name") or element.get("text") or "").strip()
                if name:
                    return "role", name
    match = re.search(r'data-testid=["\']?([^"\'\]]+)', target)
    if match:
        return "test_id", match.group(1)
    match = re.search(r'name=["\']?([^"\'\]]+)', target)
    if match:
        for element in elements:
            if str(element.get("element_id") or "") == match.group(1):
                if element.get("label"):
                    return "label", str(element["label"])
                if element.get("placeholder"):
                    return "placeholder", str(element["placeholder"])
        return "placeholder", match.group(1)
    text = re.sub(r"[#.\[\]()>'\"=:_-]+", " ", target).strip() or tc.title
    strategy, suggested = _find_element(text, elements)
    if strategy:
        return strategy, suggested
    strategy2, suggested2 = _find_element(tc.title, elements)
    if strategy2:
        return strategy2, suggested2
    return "", ""


def build_optimization_report(
    plan: TestPlan,
    *,
    changed_paths: list[str] | None = None,
    snapshot: dict[str, Any] | None = None,
    stability: list[CaseStability] | None = None,
) -> tuple[OptimizationReport, list[TestCase]]:
    """Deterministic non-destructive optimization report + optimized case copies."""
    elements = (snapshot or {}).get("elements") or []
    changed = [str(path) for path in (changed_paths or []) if str(path).strip()]
    stability_by_id = {item.case_id: item for item in (stability or [])}
    stability_list: list[CaseStability] = []
    stability_notes: list[dict[str, Any]] = []
    promoted: list[OptimizationItem] = []
    hardened: list[OptimizationItem] = []
    merged: list[OptimizationItem] = []
    stale: list[OptimizationItem] = []

    optimized_by_id: dict[str, TestCase] = {}
    per_case: dict[str, dict[str, Any]] = {}
    for tc in plan.test_cases:
        optimized = tc.model_copy(deep=True)
        optimized_by_id[tc.id] = optimized
        stability_info = stability_by_id.get(tc.id) or summarize_stability(tc, [])
        stability_list.append(stability_info)
        for target_case in (tc, optimized):
            target_case.flakiness_score = stability_info.flakiness_score
            target_case.pass_rate = stability_info.pass_rate
            target_case.p95_duration_ms = stability_info.p95_duration_ms
            target_case.history_runs = stability_info.runs
        if not tc.selected and tc.status == "NOT_RUN":
            meta = {
                "buckets": [],
                "reasons": [f"Skipped by smart test selection: {tc.selection_reason or 'not matched to this diff'}"],
                "suggested_priority": tc.priority,
                "flakiness_score": stability_info.flakiness_score,
                "pass_rate": stability_info.pass_rate,
                "p95_duration_ms": stability_info.p95_duration_ms,
                "history_runs": stability_info.runs,
            }
            tc.optimization = meta
            optimized.optimization = meta
            continue
        buckets: list[str] = []
        reasons: list[str] = []
        risk_reasons: list[str] = []
        suggested_priority: Priority = tc.priority

        if tc.status == "FAIL":
            risk_reasons.append("Failed in this run")
            suggested_priority = _min_priority(suggested_priority, "P0")
        if tc.retries > 0:
            risk_reasons.append(f"Required {tc.retries} self-heal retry")
            suggested_priority = _min_priority(suggested_priority, "P1")
        case_blob = " ".join([tc.title, tc.target_locator, tc.route, " ".join(tc.steps)])
        matched_routes = [route for route in changed if _route_matches(case_blob, route)]
        if matched_routes:
            risk_reasons.append(f"Touches changed route {matched_routes[0]}")
            suggested_priority = _min_priority(suggested_priority, "P1")
        t = tc.telemetry
        if t and t.captured:
            http_signals = []
            if t.failed_requests:
                http_signals.append(f"{len(t.failed_requests)} failed request(s)")
            if t.server_errors:
                http_signals.append(f"{len(t.server_errors)} server error(s)")
            if t.slow_requests:
                http_signals.append(f"{len(t.slow_requests)} slow request(s)")
            if http_signals:
                risk_reasons.append("Captured " + ", ".join(http_signals))
                suggested_priority = _min_priority(suggested_priority, "P1")
        if tc.defect_matches:
            risk_reasons.append(f"Matches workspace defect memory: {tc.defect_matches[0][:120]}")
            suggested_priority = _min_priority(suggested_priority, "P1")
        if risk_reasons:
            buckets.append("promoted")
            reasons.extend(risk_reasons)
            promoted.append(
                OptimizationItem(
                    case_id=tc.id,
                    title=tc.title,
                    current_priority=tc.priority,
                    suggested_priority=suggested_priority,
                    reasons=risk_reasons,
                )
            )
            optimized.priority = suggested_priority

        page_action = tc.action_type in (
            "smoke_check",
            "verify_error_handling",
            "mobile_check",
            "viewport_check",
            "accessibility_check",
        )
        fragile = (not page_action) and (
            tc.locator_strategy == "css"
            or tc.retries > 0
            or tc.healed
            or bool(tc.original_locator)
            or (tc.locator_strategy == "text" and (tc.target_locator or "").startswith(("#", ".", "[")))
        )
        if fragile:
            suggested_strategy, suggested_locator = _suggest_locator(tc, elements)
            locator_reasons: list[str] = []
            if tc.healed:
                locator_reasons.append(
                    f"Self-healed from {tc.original_locator or 'the original locator'} to "
                    f"{tc.locator_strategy}:{tc.target_locator}"
                )
            if tc.locator_strategy == "css" or (tc.target_locator or "").startswith(("#", ".", "[")):
                locator_reasons.append("Fragile CSS selector; prefer a role, label, placeholder or test_id locator")
            if not locator_reasons:
                locator_reasons.append("Locator needed a retry; replace it with a grounded locator")
            rec_strategy = suggested_strategy or (tc.locator_strategy if tc.locator_strategy != "css" else "")
            rec_locator = suggested_locator or (tc.target_locator if tc.locator_strategy != "css" else "")
            if tc.healed and suggested_strategy:
                rec_strategy, rec_locator = suggested_strategy, suggested_locator
            buckets.append("locator_hardened")
            reasons.extend(locator_reasons)
            hardened.append(
                OptimizationItem(
                    case_id=tc.id,
                    title=tc.title,
                    current_priority=tc.priority,
                    suggested_priority=suggested_priority,
                    reasons=locator_reasons,
                    recommended_locator_strategy=rec_strategy if rec_strategy in VALID_STRATEGIES else None,  # type: ignore[arg-type]
                    recommended_locator=rec_locator,
                )
            )
            if rec_strategy in VALID_STRATEGIES and rec_strategy not in ("", "none", "url") and rec_locator:
                optimized.locator_strategy = rec_strategy  # type: ignore[assignment]
                optimized.target_locator = rec_locator

        actual_l = (tc.actual_result or "").lower()
        stale_reasons: list[str] = []
        if (
            tc.status in ("FAIL", "BLOCKED")
            and ("not visible" in actual_l or "target locator not found" in actual_l or "locator not found" in actual_l)
            and "locator" in actual_l
        ):
            stale_reasons.append("Target element was not found on the page; confirm the route and selector")
        if any("404 " in req for req in (t.failed_requests if t else [])) and tc.action_type in ("verify_navigation", "smoke_check"):
            stale_reasons.append("Target route returned HTTP 404")
        if tc.status == "PASS" and "no explicit assertion" in (tc.automation_notes or "").lower():
            stale_reasons.append("No explicit assertion supplied; low defect signal for review")
        transient_network = tc.status == "FAIL" and any(
            marker in actual_l
            for marker in (
                "timeout",
                "timed out",
                "net::err",
                "econnreset",
                "econnrefused",
                "connection reset",
                "502",
                "503",
                "504",
                "temporarily unavailable",
                "networkerror",
            )
        )
        guard_stale = bool(
            stale_reasons
            and transient_network
            and stability_info.prior_pass_count >= 1
            and not any("not visible" in r.lower() or "404" in r.lower() for r in stale_reasons)
        )
        if stale_reasons and guard_stale:
            note = (
                f"Not marked stale: {stability_info.prior_pass_count} prior pass(es) and the current failure "
                "looks like a transient network problem."
            )
            reasons.append(note)
            stability_notes.append({"case_id": tc.id, "title": tc.title, "note": note})
        elif stale_reasons:
            buckets.append("stale_candidate")
            reasons.extend(stale_reasons)
            stale.append(
                OptimizationItem(
                    case_id=tc.id,
                    title=tc.title,
                    current_priority=tc.priority,
                    suggested_priority=suggested_priority,
                    reasons=stale_reasons,
                )
            )

        meta = {
            "buckets": buckets,
            "reasons": reasons,
            "suggested_priority": suggested_priority,
            "recommended_locator_strategy": (
                optimized.locator_strategy if "locator_hardened" in buckets else None
            ),
            "recommended_locator": optimized.target_locator if "locator_hardened" in buckets else "",
            "flakiness_score": stability_info.flakiness_score,
            "pass_rate": stability_info.pass_rate,
            "p95_duration_ms": stability_info.p95_duration_ms,
            "history_runs": stability_info.runs,
        }
        per_case[tc.id] = meta
        tc.optimization = meta
        optimized.optimization = meta

    # Duplicate candidates: same route + action + target/intent, all passing with no added failure signal.
    groups: dict[tuple[str, ...], list[TestCase]] = {}
    for tc in plan.test_cases:
        if not tc.selected:
            continue
        route_key = urlparse(tc.route or (tc.target_locator if tc.locator_strategy == "url" else "") or plan.target_url).path or "/"
        signature = (
            route_key.rstrip("/") or "/",
            tc.action_type,
            _norm(tc.target_locator),
            _norm(tc.expected_result)[:90],
        )
        groups.setdefault(signature, []).append(tc)
    for group in groups.values():
        if len(group) < 2:
            continue
        if any(
            c.status != "PASS" or c.retries > 0 or c.defect_matches or c.status == "FAIL"
            for c in group
        ):
            continue
        primary = group[0]
        for duplicate in group[1:]:
            item = OptimizationItem(
                case_id=duplicate.id,
                title=duplicate.title,
                current_priority=duplicate.priority,
                suggested_priority=duplicate.priority,
                reasons=[f"Covers the same route, action and assertion as {primary.id} with no extra failure signal"],
                related_case_ids=[primary.id],
            )
            merged.append(item)
            meta = per_case.get(duplicate.id, {})
            buckets = list(dict.fromkeys([*(meta.get("buckets") or []), "merged_candidate"]))
            reasons = [*(meta.get("reasons") or []), *item.reasons]
            meta.update({"buckets": buckets, "reasons": reasons, "related_case_ids": [primary.id]})
            duplicate.optimization = meta
            if duplicate.id in optimized_by_id:
                optimized_by_id[duplicate.id].optimization = meta

    by_id = {item.case_id: item for item in stability_list}
    for bucket in (promoted, hardened, merged, stale):
        for item in bucket:
            info = by_id.get(item.case_id)
            if info is not None:
                item.flakiness_score = info.flakiness_score
                item.pass_rate = info.pass_rate
                item.p95_duration_ms = info.p95_duration_ms
                item.history_runs = info.runs
    not_selected = sum(1 for tc in plan.test_cases if not tc.selected)
    counts = {
        "total": len(plan.test_cases),
        "selected": sum(1 for tc in plan.test_cases if tc.selected),
        "not_selected": not_selected,
        "promoted": len(promoted),
        "locator_hardened": len(hardened),
        "merged_candidate": len(merged),
        "stale_candidate": len(stale),
        "unchanged": sum(
            1
            for tc in plan.test_cases
            if tc.selected and not (tc.optimization.get("buckets") if tc.optimization else [])
        ),
    }
    summary = (
        f"Checked {counts['total']} case(s): {counts['promoted']} promoted for risk, "
        f"{counts['locator_hardened']} locator(s) to harden, {counts['merged_candidate']} duplicate(s) to review, "
        f"{counts['stale_candidate']} stale candidate(s) to confirm. "
        + (f"{not_selected} not selected for this diff. " if not_selected else "")
        + "No tests were deleted or silently rewritten."
    )
    report = OptimizationReport(
        method="deterministic",
        summary=summary,
        counts=counts,
        promoted=promoted,
        locator_hardened=hardened,
        merged_candidate=merged,
        stale_candidate=stale,
        changed_paths=changed,
        flakiness_scores={tc.id: tc.flakiness_score for tc in plan.test_cases},
        stability=stability_list,
        stability_notes=stability_notes,
    )
    optimized_cases = [optimized_by_id[tc.id] for tc in plan.test_cases]
    return report, optimized_cases



async def refine_optimization_report(
    report: OptimizationReport,
    model: str | None = None,
    api_key: str | None = None,
    provider: str | None = None,
    base_url: str | None = None,
) -> OptimizationReport:
    """Optional LLM copy polish. Never changes buckets, counts or case decisions."""
    settings = get_settings()
    client = LLMClient(settings, api_key=api_key, provider=provider, base_url=base_url)
    if not client.enabled:
        return report
    payload = {
        "counts": report.counts,
        "promoted": [{"id": i.case_id, "reasons": i.reasons} for i in report.promoted[:10]],
        "locator_hardened": [{"id": i.case_id, "reasons": i.reasons} for i in report.locator_hardened[:10]],
        "merged_candidate": [{"id": i.case_id, "reasons": i.reasons} for i in report.merged_candidate[:10]],
        "stale_candidate": [{"id": i.case_id, "reasons": i.reasons} for i in report.stale_candidate[:10]],
    }
    try:
        resp = await client.chat(
            system=(
                "Rewrite the optimization summary in one plain-English sentence for an engineering team. "
                "Use only the counts and reasons provided. Never invent facts, cases or results. "
                'Return JSON {"summary": "..."}'
            ),
            user=str(payload),
            model=model or settings.zentriq_healer_model,
            temperature=0.1,
            schema={
                "type": "object",
                "properties": {"summary": {"type": "string"}},
                "required": ["summary"],
                "additionalProperties": False,
            },
            schema_name="zentriq_optimization_summary",
            max_tokens=220,
        )
        data = json.loads(resp.content)
        summary = str(data.get("summary") or "").strip()
        if summary:
            return report.model_copy(update={"method": "deterministic+llm", "summary": summary[:500]})
    except Exception:  # noqa: BLE001 - copy polish is optional
        return report
    return report
