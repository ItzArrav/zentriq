from __future__ import annotations

from zentriq.optimizer import (
    build_optimization_report,
    match_defects,
    normalize_external_cases,
)
from zentriq.schemas import CaseTelemetry, HttpRequestInfo, TestCase, TestPlan


def _case(case_id: str, *, priority: str = "P2", status: str = "PASS", **extra) -> TestCase:
    data = {
        "id": case_id,
        "priority": priority,
        "category": "Functional",
        "technique": "Smoke",
        "role_or_state": "guest",
        "title": f"Case {case_id}",
        "preconditions": "",
        "test_data": "",
        "steps": ["Open the page"],
        "action_type": "click_element",
        "locator_strategy": "text",
        "target_locator": "Login",
        "expected_result": "Dashboard appears",
        "status": status,
        "actual_result": "Dashboard appeared" if status == "PASS" else "AssertionError: boom",
    }
    data.update(extra)
    return TestCase(**data)


def test_normalize_external_cases_grounds_routes_and_selectors() -> None:
    snapshot = {
        "url": "https://example.test/",
        "title": "Example",
        "elements": [
            {"tag": "input", "type": "text", "label": "Username", "placeholder": "Username", "element_id": "user", "test_id": "username-input", "name": "Username", "text": ""},
            {"tag": "button", "type": "submit", "label": "", "placeholder": "", "element_id": "", "test_id": "", "name": "Login", "text": "Login"},
        ],
    }
    raw = [
        {
            "id": "EXT-001",
            "title": "Home route loads",
            "priority": "P1",
            "route": "/",
            "steps": ["Open home"],
            "assertions": ["Title is visible"],
        },
        {
            "title": "Username field accepts a value",
            "priority": "P2",
            "selector": "#user",
            "steps": ["Type a username"],
        },
        {
            "id": "EXT-003",
            "title": "Mobile layout has no overflow",
            "priority": "P3",
            "route": "/",
            "steps": ["Check 390px viewport"],
        },
    ]

    cases = normalize_external_cases(raw, snapshot, "https://example.test/")

    assert len(cases) == 3
    assert cases[0].origin == "external"
    assert cases[0].route == "https://example.test/"
    assert cases[0].locator_strategy == "url"
    assert cases[0].target_locator == "https://example.test/"
    assert cases[1].locator_strategy == "css"
    assert cases[1].target_locator == "#user"
    assert cases[2].action_type in ("mobile_check", "viewport_check")
    assert "No explicit assertion supplied" in cases[1].automation_notes


def test_optimization_report_buckets_without_deleting_cases() -> None:
    failed = _case(
        "TC-001",
        priority="P2",
        status="FAIL",
        route="https://example.test/login",
        telemetry=CaseTelemetry(
            captured=True,
            failed_requests=["500 https://example.test/api/login"],
            slow_requests=[HttpRequestInfo(method="POST", url="https://example.test/api/login", status=500, duration_ms=1800)],
        ),
        defect_matches=["login failure memory"],
    )
    css_case = _case(
        "TC-002",
        priority="P2",
        locator_strategy="css",
        target_locator="#user",
        title="Username input accepts text",
    )
    dup_a = _case(
        "TC-003",
        priority="P3",
        route="https://example.test/cart",
        target_locator="Checkout",
        expected_result="Cart updates",
    )
    dup_b = _case(
        "TC-004",
        priority="P3",
        route="https://example.test/cart",
        target_locator="Checkout",
        expected_result="Cart updates",
    )
    stale = _case(
        "TC-005",
        status="FAIL",
        actual_result="TargetNotFound: Locator 'Old button' (text) not visible",
        target_locator="Old button",
    )
    plan = TestPlan(
        product="web",
        target_url="https://example.test/",
        test_cases=[failed, css_case, dup_a, dup_b, stale],
    )
    snapshot = {
        "elements": [
            {"tag": "input", "type": "text", "label": "Username", "placeholder": "Username", "element_id": "user", "test_id": "username-input", "name": "Username", "text": ""}
        ]
    }

    report, optimized = build_optimization_report(plan, changed_paths=["/login"], snapshot=snapshot)

    assert len(optimized) == len(plan.test_cases) == 5
    promoted_ids = {item.case_id for item in report.promoted}
    assert "TC-001" in promoted_ids
    assert report.counts["promoted"] >= 1
    assert report.counts["locator_hardened"] >= 1
    assert report.counts["merged_candidate"] == 1
    assert report.counts["stale_candidate"] >= 1
    hardened = {item.case_id: item for item in report.locator_hardened}
    assert hardened["TC-002"].recommended_locator == "username-input"
    assert hardened["TC-002"].recommended_locator_strategy == "test_id"
    assert report.merged_candidate[0].case_id in ("TC-003", "TC-004")
    assert optimized[0].priority == "P0"
    assert optimized[1].locator_strategy == "test_id"
    assert "No tests were deleted" in report.summary


def test_match_defects_attaches_matching_memory() -> None:
    case = _case("TC-001", title="Login rejects empty password", route="https://example.test/login")
    match_defects([case], ["failure: login rejects empty password regression on login page"])
    assert case.defect_matches
    assert "login" in case.defect_matches[0].lower()
