from __future__ import annotations

from types import SimpleNamespace

from zentriq import agents
from zentriq.audit import build_run_audit
from zentriq.schemas import TestCase, TestPlan
from zentriq.site_audit import build_site_audit


def _case(case_id: str = "TC-001", **extra) -> TestCase:
    data = {
        "id": case_id, "priority": "P1", "category": "Functional", "technique": "Smoke",
        "role_or_state": "guest", "title": "Fill search", "preconditions": "", "test_data": "",
        "steps": ["Fill"], "action_type": "fill_and_submit", "locator_strategy": "text",
        "target_locator": "search_query", "expected_result": "No errors",
    }
    data.update(extra)
    return TestCase(**data)


def test_unnamed_input_gets_css_id_locator_and_survives_grounding():
    unnamed = {"tag": "input", "type": "text", "name": "", "label": "", "placeholder": "",
               "text": "", "test_id": "", "element_id": "search_query", "role": "", "href": ""}
    buttons = {"tag": "button", "type": "submit", "name": "Search", "label": "", "placeholder": "",
               "text": "Search", "test_id": "", "element_id": "", "role": "button", "href": ""}
    snapshot = {
        "url": "https://www.youtube.com/", "title": "YouTube",
        "elements": [unnamed, buttons],
        "console_errors": [], "page_errors": [], "failed_requests": [], "server_errors": [],
        "a11y": {"h1_count": 0, "unnamed_controls": 1, "images_missing_alt": 0, "has_viewport_meta": False},
    }
    plan = agents.fallback_plan(snapshot)
    fill = next(c for c in plan.test_cases if c.action_type == "fill_and_submit")
    assert fill.locator_strategy == "css"
    assert fill.target_locator == "#search_query"
    fitted = agents._fit_plan(plan, 20, "web", None, snapshot)
    assert any(c.target_locator == "#search_query" and c.locator_strategy == "css" for c in fitted.test_cases)


def test_healer_never_maps_fill_to_a_button():
    tc = _case()
    button_only = [{"tag": "button", "type": "submit", "name": "Search", "label": "", "placeholder": "", "text": "Search", "test_id": ""}]
    assert agents.heuristic_heal(tc, button_only) is None
    input_el = [{"tag": "input", "type": "search", "name": "Search", "label": "", "placeholder": "", "text": "", "test_id": ""}]
    patch = agents.heuristic_heal(tc, input_el)
    assert patch is not None and patch.target_locator == "Search"


def test_audit_counts_only_real_security_blocks():
    run = SimpleNamespace(
        id="00000000-0000-0000-0000-000000000001",
        workspace_id="00000000-0000-0000-0000-000000000002",
        url="https://www.youtube.com/", product="web", status="COMPLETED",
        config={"triggered_by": "api"}, stats={},
    )
    security = {
        "blocked_ssrf": {
            "count": 24,
            "by_reason": {"dns_unresolved": 12, "blocked_resource_type": 11, "private_host": 1},
            "samples": [
                {"url": "https://rr.googlevideo.com", "reason": "dns_unresolved"},
                {"url": "https://www.youtube.com/audio.mp3", "reason": "blocked_resource_type"},
                {"url": "http://127.0.0.1/", "reason": "private_host"},
            ],
        },
        "injection_attempts": 0,
    }
    audit = build_run_audit(run, TestPlan(product="web", target_url=run.url), {}, security=security)  # type: ignore[arg-type]
    assert audit["blocked_ssrf"] == 1
    assert audit["blocked_ssrf_by_reason"] == {"private_host": 1}
    assert audit["blocked_requests_by_reason"]["dns_unresolved"] == 12
    assert len(audit["blocked_ssrf_samples"]) == 1
    assert audit["risk_level"] == "low"


def test_site_audit_warn_title_is_truthful():
    audit = build_site_audit({
        "url": "https://www.youtube.com/", "title": "YouTube", "lang": "en",
        "a11y": {"h1_count": 1, "unnamed_controls": 0, "images_missing_alt": 0, "has_viewport_meta": True},
    })
    title_check = next(c for c in audit.checks if c.id == "seo-title")
    assert title_check.status == "warn"
    assert "outside the recommended range" in title_check.title
    assert "in range" not in title_check.title
