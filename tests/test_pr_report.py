from __future__ import annotations

from zentriq.pr_report import build_pr_report, format_pr_report
from zentriq.schemas import CaseTelemetry, HttpRequestInfo, TestCase, TestPlan


def make_case(case_id: str, priority: str, status: str) -> TestCase:
    return TestCase(
        id=case_id,
        priority=priority,
        category="Smoke",
        technique="Role",
        role_or_state="guest",
        title=f"Case {case_id}",
        preconditions="",
        test_data="",
        steps=["Open the page"],
        action_type="verify_navigation",
        locator_strategy="none",
        target_locator="",
        expected_result="Page renders",
        status=status,
        actual_result="Not executed" if status != "PASS" else "Page rendered",
    )


def test_pr_report_blocks_on_p0_failure() -> None:
    plan = TestPlan(
        product="pr",
        target_url="https://example.test",
        application_summary="Checkout review",
        test_cases=[
            make_case("TC-001", "P0", "FAIL"),
            make_case("TC-002", "P2", "PASS"),
        ],
    )

    report = build_pr_report(plan, {"status": "COMPLETED"}, ["/checkout"])

    assert report["status"] == "Regressions Found"
    assert report["tone"] == "fail"
    assert report["gate"] == "BLOCKED"
    assert report["tests"]["p0_failures"] == 1
    assert report["changed_paths"] == ["/checkout"]
    assert report["http"]["captured"] is False


def test_pr_report_passes_without_regressions() -> None:
    plan = TestPlan(
        product="pr",
        target_url="https://example.test",
        test_cases=[make_case("TC-001", "P0", "PASS"), make_case("TC-002", "P2", "PASS")],
    )

    report = build_pr_report(plan, {"status": "COMPLETED"})

    assert report["status"] == "No Regressions"
    assert report["tone"] == "pass"
    assert report["gate"] == "PASS"
    assert report["tests"] == {
        "total": 2,
        "passed": 2,
        "failed": 0,
        "blocked": 0,
        "p0_failures": 0,
        "p1_failures": 0,
        "healed": 0,
    }


def test_pr_report_marks_failed_runs_blocked() -> None:
    plan = TestPlan(product="pr", target_url="https://example.test", test_cases=[])

    report = build_pr_report(plan, {"status": "FAILED"})

    assert report["status"] == "Blocked"
    assert report["tone"] == "warning"


def test_pr_report_includes_captured_http_only() -> None:
    case = make_case("TC-001", "P1", "FAIL")
    case.telemetry = CaseTelemetry(
        captured=True,
        request_count=3,
        failed_requests=["500 https://example.test/api/login"],
        server_errors=["503 https://example.test/api/session"],
        slow_requests=[
            HttpRequestInfo(
                method="GET",
                url="https://example.test/app.js",
                status=200,
                duration_ms=1600,
            )
        ],
    )
    plan = TestPlan(product="pr", target_url="https://example.test", test_cases=[case])

    report = build_pr_report(plan, {"status": "COMPLETED"})

    assert report["http"]["captured"] is True
    assert len(report["http"]["failed"]) == 2
    assert report["http"]["slow"][0]["duration_ms"] == 1600
    markdown = format_pr_report(report)
    assert "### Failed / Slow HTTP Requests" in markdown
    assert "app.js" in markdown
    assert "1600ms" in markdown


def test_pr_report_markdown_states_missing_telemetry() -> None:
    plan = TestPlan(
        product="pr",
        target_url="https://example.test",
        test_cases=[make_case("TC-001", "P0", "PASS")],
    )

    markdown = format_pr_report(build_pr_report(plan, {"status": "COMPLETED"}))

    assert "### Summary" in markdown
    assert "### Areas for Improvement" in markdown
    assert "### Tests Run" in markdown
    assert "HTTP telemetry was not captured" in markdown
