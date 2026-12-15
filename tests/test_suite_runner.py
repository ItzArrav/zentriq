from __future__ import annotations

from zentriq.schemas import TestCase, TestPlan
from zentriq.suite_runner import run_generated_suite


def _case(case_id: str, status: str = "PASS") -> TestCase:
    return TestCase(
        id=case_id,
        priority="P0",
        category="Smoke",
        technique="Smoke",
        role_or_state="guest",
        title=f"Case {case_id}",
        preconditions="",
        test_data="",
        steps=["Run check"],
        action_type="smoke_check",
        locator_strategy="none",
        target_locator="",
        expected_result="Passes",
        status=status,
    )


def _write_suite(tmp_path) -> None:
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "test_zentriq_suite.py").write_text(
        "def test_tc_001_passes():\n    assert True\n\n"
        "def test_tc_002_fails():\n    assert False, 'bug reproduced'\n",
        encoding="utf-8",
    )


async def test_suite_runner_maps_results_to_cases(tmp_path) -> None:
    _write_suite(tmp_path)
    plan = TestPlan(
        product="web",
        target_url="https://example.test",
        test_cases=[_case("TC-001"), _case("TC-002", "FAIL")],
    )

    result = await run_generated_suite(plan, tmp_path)

    assert result["status"] == "failed"
    assert result["counts"] == {"passed": 1, "failed": 1, "error": 0, "skipped": 0, "total": 2}
    by_case = {item["case_id"]: item for item in result["tests"]}
    assert by_case["TC-001"]["status"] == "passed"
    assert by_case["TC-002"]["status"] == "failed"
    assert "bug reproduced" in by_case["TC-002"]["message"]


async def test_suite_runner_filters_cases(tmp_path) -> None:
    _write_suite(tmp_path)
    plan = TestPlan(
        product="web",
        target_url="https://example.test",
        test_cases=[_case("TC-001"), _case("TC-002", "FAIL")],
    )

    result = await run_generated_suite(plan, tmp_path, case_ids=["TC-001"])

    assert result["status"] == "passed"
    assert result["counts"]["total"] == 1
    assert result["tests"][0]["case_id"] == "TC-001"
    assert result["tests"][0]["status"] == "passed"


async def test_suite_runner_reports_missing_file(tmp_path) -> None:
    plan = TestPlan(product="web", target_url="https://example.test", test_cases=[_case("TC-001")])
    result = await run_generated_suite(plan, tmp_path)
    assert result["status"] == "missing"
