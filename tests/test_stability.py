from __future__ import annotations

from zentriq.optimizer import build_optimization_report
from zentriq.schemas import CaseStability, TestCase, TestPlan
from zentriq.stability import stability_key, summarize_stability


def _case(case_id: str, status: str = "PASS", **extra) -> TestCase:
    data = {
        "id": case_id,
        "priority": "P2",
        "category": "Functional",
        "technique": "Smoke",
        "role_or_state": "guest",
        "title": "Login form validates input",
        "preconditions": "",
        "test_data": "",
        "steps": ["Click Login"],
        "action_type": "click_element",
        "locator_strategy": "text",
        "target_locator": "Login",
        "expected_result": "Dashboard appears",
        "route": "https://example.test/login",
        "status": status,
        "actual_result": "Dashboard appeared" if status == "PASS" else "Timeout waiting for response",
        "elapsed_ms": 900,
    }
    data.update(extra)
    return TestCase(**data)


def test_stability_key_is_stable_across_runs() -> None:
    a = _case("TC-001")
    b = _case("TC-999")
    assert stability_key(a) == stability_key(b)
    assert len(stability_key(a)) == 40


def test_summarize_stability_last_five_runs_flakiness_and_p95() -> None:
    case = _case("TC-001", "PASS", elapsed_ms=1500)
    prior = [
        {"status": "PASS", "duration_ms": 1000},
        {"status": "FAIL", "duration_ms": 1400},
        {"status": "PASS", "duration_ms": 1200},
    ]
    info = summarize_stability(case, prior)
    assert info.runs == 4
    assert info.pass_rate == 0.75
    assert info.flakiness_score == 0.75
    assert info.p95_duration_ms == 1500
    assert info.prior_pass_count == 2
    assert info.statuses == ["PASS", "FAIL", "PASS", "PASS"]
    assert info.enough_history is True


def test_optimization_report_exposes_flakiness_and_guards_network_failure() -> None:
    pass_case = _case("TC-001", "PASS")
    pass_case.defect_matches = ["failure: login regression memory"]
    network_case = _case("TC-002", "FAIL", actual_result="TimeoutError: net::ERR_CONNECTION_RESET")
    network_case.automation_notes = "No explicit assertion supplied"
    plan = TestPlan(product="web", target_url="https://example.test/", test_cases=[pass_case, network_case])
    stability = [
        CaseStability(case_id="TC-001", runs=5, pass_rate=0.6, flakiness_score=0.96, p95_duration_ms=1200, enough_history=True, prior_pass_count=2),
        CaseStability(case_id="TC-002", runs=4, pass_rate=0.75, flakiness_score=0.75, p95_duration_ms=3100, enough_history=True, prior_pass_count=3),
    ]

    report, _ = build_optimization_report(plan, stability=stability)

    assert report.flakiness_scores["TC-001"] == 0.96
    assert report.flakiness_scores["TC-002"] == 0.75
    assert plan.test_cases[0].flakiness_score == 0.96
    assert plan.test_cases[0].p95_duration_ms == 1200
    promoted = {item.case_id: item for item in report.promoted}
    assert promoted["TC-001"].flakiness_score == 0.96
    assert promoted["TC-001"].history_runs == 5
    stale_ids = {item.case_id for item in report.stale_candidate}
    assert "TC-002" not in stale_ids
