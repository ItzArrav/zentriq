"""PR-diff-aware smart test selection.

Maps changed files/routes and historical defect memory to imported/planned test
cases so PR runs execute the impacted subset instead of the entire suite.
Unmatched changes fall back to P0 smoke coverage, never to zero tests.
"""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlparse

from .schemas import TestCase, TestPlan, TestSelectionItem, TestSelectionReport

STOPWORDS = {
    "src", "app", "pages", "page", "components", "component", "views", "view", "routes",
    "route", "index", "main", "lib", "utils", "util", "api", "test", "tests", "spec",
    "html", "htm", "css", "scss", "js", "jsx", "ts", "tsx", "py", "json", "vue", "svelte",
    "the", "and", "for", "with", "from", "that", "this", "case", "cases", "should", "must",
    "when", "then", "into", "onto", "have", "has", "does",
}


def _tokens(value: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[a-z0-9]+", (value or "").lower())
        if len(token) >= 3 and token not in STOPWORDS
    }


def _norm_route(route: str) -> str:
    raw = (route or "").strip()
    if not raw:
        return ""
    if raw.startswith(("http://", "https://")):
        path = urlparse(raw).path or "/"
    else:
        path = raw.split("?", 1)[0].split("#", 1)[0]
    if not path.startswith("/"):
        path = "/" + path
    if len(path) > 1:
        path = path.rstrip("/")
    return path or "/"


def routes_from_file(path: str) -> tuple[list[str], set[str]]:
    """Public wrapper: routes/tokens a changed file maps to (used by code review)."""
    return _routes_from_file(path)


def _routes_from_file(path: str) -> tuple[list[str], set[str]]:
    clean = path.replace("\\", "/").strip().lstrip("./")
    lower = clean.lower()
    without_ext = re.sub(r"\.[a-z0-9]+$", "", lower)
    parts = [part for part in without_ext.split("/") if part]
    routes: list[str] = []
    if "pages/" in lower:
        after = without_ext.split("pages/", 1)[1]
        segments = [seg for seg in after.split("/") if seg and seg not in ("index",)]
        routes.append("/" + "/".join(segments))
    if re.search(r"(^|/)app/", lower):
        after = re.split(r"(^|/)app/", without_ext, maxsplit=1)[-1]
        segments = [seg for seg in after.split("/") if seg and seg not in ("page", "index", "layout")]
        routes.append("/" + "/".join(segments))
    if re.search(r"(^|/)(routes|views)/", lower):
        after = re.split(r"(^|/)(?:routes|views)/", without_ext, maxsplit=1)[-1]
        segments = [seg for seg in after.split("/") if seg and seg not in ("index",)]
        routes.append("/" + "/".join(segments))
    if parts and parts[-1] in ("index", "home", "main"):
        routes.append("/")
    routes = [_norm_route(route) for route in routes if route]
    tokens = _tokens(without_ext)
    return list(dict.fromkeys(routes)), tokens


def _case_tokens(case: TestCase) -> set[str]:
    return _tokens(
        " ".join(
            [
                case.title,
                case.route,
                case.target_locator,
                " ".join(case.tags),
                " ".join(case.steps),
                case.expected_result,
                case.category,
                case.technique,
            ]
        )
    )


def _case_routes(case: TestCase, base_path: str) -> set[str]:
    routes: set[str] = set()
    if case.route:
        routes.add(_norm_route(case.route))
    if case.locator_strategy == "url" and case.target_locator.startswith(("http://", "https://")):
        routes.add(_norm_route(case.target_locator))
    for found in re.findall(r"https?://[^\s'\"]+", " ".join([case.title, *case.steps])):
        routes.add(_norm_route(found))
    if not routes:
        routes.add(base_path or "/")
    return routes


def _selection_enabled(config: dict[str, Any] | None, product: str) -> bool:
    config = config or {}
    if config.get("smart_selection") is False or config.get("smart_test_selection") is False:
        return False
    if config.get("smart_selection") is True or config.get("smart_test_selection") is True:
        return True
    return product == "pr"


def select_impacted_cases(
    plan: TestPlan,
    *,
    changed_paths: list[str] | None = None,
    changed_files: list[str] | None = None,
    deleted_files: list[str] | None = None,
    config: dict[str, Any] | None = None,
    enabled: bool | None = None,
) -> TestSelectionReport:
    """Mark each case selected/skipped based on PR diff mapping and defect memory."""
    config = config or {}
    changed_routes = [_norm_route(p) for p in (changed_paths or []) if str(p).strip()]
    files = [str(f).strip() for f in (changed_files or []) if str(f).strip()]
    deleted = [str(f).strip() for f in (deleted_files or []) if str(f).strip()]
    all_files = files + deleted
    diff_present = bool(changed_routes or all_files)
    do_select = (enabled if enabled is not None else _selection_enabled(config, plan.product)) and diff_present
    base_path = _norm_route(plan.target_url)

    if not do_select:
        summary = (
            "Smart selection is disabled for this run; all cases were executed."
            if diff_present
            else "No changed routes or files were supplied; all cases were selected."
        )
        items = [
            TestSelectionItem(
                case_id=tc.id,
                title=tc.title,
                selected=True,
                reasons=[summary],
            )
            for tc in plan.test_cases
        ]
        for tc in plan.test_cases:
            tc.selected = True
            tc.selection_reason = summary
        return TestSelectionReport(
            mode="all",
            summary=summary,
            total=len(plan.test_cases),
            selected_count=len(plan.test_cases),
            skipped_count=0,
            changed_routes=changed_routes,
            changed_files=files,
            deleted_files=deleted,
            items=items,
        )

    file_routes: dict[str, list[str]] = {}
    file_tokens: dict[str, set[str]] = {}
    for path in all_files:
        routes, tokens = _routes_from_file(path)
        file_routes[path] = routes
        file_tokens[path] = tokens
        for route in routes:
            if route not in changed_routes:
                changed_routes.append(route)

    always_tags = {str(tag).strip().lower() for tag in (config.get("always_run_tags") or []) if str(tag).strip()}
    always_cases = {str(case).strip() for case in (config.get("always_run_cases") or []) if str(case).strip()}

    items: list[TestSelectionItem] = []
    selected_ids: list[str] = []
    for case in plan.test_cases:
        case_tokens = _case_tokens(case)
        case_routes = _case_routes(case, base_path)
        reasons: list[str] = []
        matched_routes: list[str] = []
        matched_tokens: list[str] = []

        for route in changed_routes:
            if route == "/":
                hit = "/" in case_routes
            else:
                hit = route in case_routes or any(
                    route in _norm_route(found) for found in case_routes
                )
                if not hit:
                    hit = any(route.lower() in step.lower() for step in case.steps) or route.lower() in case.title.lower()
            if hit:
                matched_routes.append(route)
        if matched_routes:
            reasons.append(f"Affected route: {', '.join(matched_routes[:3])}")

        for path in all_files:
            lowered_path = path.lower()
            tag_hit = [tag for tag in case.tags if tag.lower() in lowered_path or lowered_path.endswith(tag.lower().strip("/"))]
            token_overlap = sorted(file_tokens[path] & case_tokens)
            if tag_hit or token_overlap:
                matched_tokens.extend(tag_hit + token_overlap)
                reasons.append(f"Changed file match: {path}")

        if case.defect_matches:
            reasons.append(f"Past defect memory: {case.defect_matches[0][:140]}")
        if case.id in always_cases:
            reasons.append("Always-run case configured")
        if always_tags and {tag.lower() for tag in case.tags} & always_tags:
            reasons.append("Always-run tag configured")

        # De-duplicate matched tokens while preserving order.
        matched_tokens = list(dict.fromkeys(matched_tokens))
        selected = bool(reasons)
        if selected:
            selected_ids.append(case.id)
        item = TestSelectionItem(
            case_id=case.id,
            title=case.title,
            selected=selected,
            reasons=reasons or ["Not matched to changed routes, changed files or defect memory"],
            matched_routes=list(dict.fromkeys(matched_routes)),
            matched_tokens=matched_tokens[:20],
        )
        items.append(item)
        case.selected = selected
        case.selection_reason = "; ".join(item.reasons)

    fallback = ""
    if not selected_ids and plan.test_cases:
        fallback = "No direct diff match; fell back to P0 cases."
        for case in plan.test_cases:
            if case.priority == "P0":
                case.selected = True
                case.selection_reason = fallback
                selected_ids.append(case.id)
                for item in items:
                    if item.case_id == case.id:
                        item.selected = True
                        item.reasons = [fallback]
        if not selected_ids:
            first = plan.test_cases[0]
            first.selected = True
            first.selection_reason = "No direct diff match and no P0 cases; selected first case as smoke fallback."
            selected_ids.append(first.id)
            for item in items:
                if item.case_id == first.id:
                    item.selected = True
                    item.reasons = [first.selection_reason]

    selected_count = sum(1 for item in items if item.selected)
    skipped_count = len(items) - selected_count
    files_text = f", {len(all_files)} changed file(s)" if all_files else ""
    routes_text = f"{len(changed_routes)} changed route(s)" if changed_routes else "0 changed routes"
    summary = (
        f"Smart selection: {selected_count} of {len(items)} case(s) selected for "
        f"{routes_text}{files_text}; {skipped_count} skipped."
    )
    if fallback:
        summary += f" {fallback}"
    return TestSelectionReport(
        mode="smart",
        summary=summary,
        total=len(items),
        selected_count=selected_count,
        skipped_count=skipped_count,
        changed_routes=changed_routes,
        changed_files=files,
        deleted_files=deleted,
        items=items,
    )
