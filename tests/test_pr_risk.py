from __future__ import annotations

from zentriq.pr_report import build_pr_report, format_pr_report
from zentriq.pr_risk import apply_pr_risk, assess_pr_risk
from zentriq.schemas import TestCase, TestPlan


def _case(case_id: str, priority: str = "P2", title: str = "Home loads", target: str = "/") -> TestCase:
    return TestCase(
        id=case_id,
        priority=priority,
        category="Functional",
        technique="Smoke",
        role_or_state="guest",
        title=title,
        preconditions="",
        test_data="",
        steps=["Open the page"],
        action_type="click_element",
        locator_strategy="text",
        target_locator=target,
        expected_result="Page loads",
        status="PASS",
        actual_result="Page loaded",
    )


def test_assess_pr_risk_flags_high_risk_files() -> None:
    risk = assess_pr_risk(
        {
            "changed_files": [
                "db/migrations/0001_create_users.sql",
                "src/auth/session.ts",
                ".github/workflows/deploy.yml",
                "package-lock.json",
            ],
            "deleted_files": ["src/pages/old.tsx"],
            "changed_paths": ["/login", "/old"],
        }
    )
    rules = {signal.rule for signal in risk.signals}
    assert risk.level == "high"
    assert {"database_migration", "auth_security", "ci_workflow", "dependency_manifest", "deleted_route"} <= rules
    assert risk.affected_routes == ["/login", "/old"]
    assert any(s.target_priority == "P0" for s in risk.signals)


def test_assess_pr_risk_low_without_sensitive_paths() -> None:
    risk = assess_pr_risk({"changed_files": ["src/components/Button.tsx"], "changed_paths": ["/button"]})
    assert risk.level == "low"
    assert risk.signals == []


def test_apply_pr_risk_elevates_matching_cases() -> None:
    risk = assess_pr_risk({"changed_files": ["src/auth/login.ts"], "changed_paths": ["/login"]})
    login_case = _case("TC-001", "P2", "Login form validates input", "Login")
    other_case = _case("TC-002", "P3", "Footer link works", "About")
    apply_pr_risk([login_case, other_case], risk)
    assert login_case.priority == "P0"
    assert "TC-001" in risk.elevated_cases


def test_pr_report_includes_risk_and_baseline_comparison() -> None:
    plan = TestPlan(product="pr", target_url="https://example.test", test_cases=[_case("TC-001", "P1", "Home loads", "/")])
    risk = assess_pr_risk({"changed_files": ["src/auth/session.ts"], "changed_paths": ["/"]})
    comparison = {
        "available": True,
        "baseline_run_id": "abcdef12-0000-0000-0000-000000000000",
        "baseline_url": "https://example.test",
        "counts": {"regressions": 1, "fixed": 0, "unchanged": 0},
        "regressions": [{"case_id": "TC-001", "title": "Home loads", "before_status": "PASS", "after_status": "FAIL"}],
        "fixed": [],
        "visual_diff_pct": 4.2,
    }
    report = build_pr_report(plan, {"status": "COMPLETED"}, ["/"], pr_risk=risk, comparison=comparison)
    assert report["risk"]["level"] == "high"
    assert report["comparison"]["available"] is True
    markdown = format_pr_report(report)
    assert "**Risk:** High" in markdown
    assert "### Baseline comparison" in markdown
    assert "1 regression(s)" in markdown
    assert "Visual diff 4.2%." in markdown
