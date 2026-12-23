from __future__ import annotations

from zentriq.schemas import TestCase, TestPlan
from zentriq.test_selector import select_impacted_cases


def _case(case_id: str, title: str, route: str, priority: str = "P2", tags: list[str] | None = None, defect=None) -> TestCase:
    return TestCase(
        id=case_id,
        priority=priority,
        category="Functional",
        technique="Smoke",
        role_or_state="guest",
        title=title,
        preconditions="",
        test_data="",
        steps=[f"Open {route}"],
        action_type="click_element",
        locator_strategy="url",
        target_locator=f"https://example.test{route}",
        expected_result="Page loads",
        route=f"https://example.test{route}",
        tags=tags or [],
        defect_matches=defect or [],
    )


def test_smart_selection_maps_routes_files_and_history() -> None:
    plan = TestPlan(
        product="pr",
        target_url="https://example.test/",
        test_cases=[
            _case("TC-001", "Checkout button works", "/checkout", tags=["checkout"]),
            _case("TC-002", "Login form validates input", "/login", tags=["auth"]),
            _case("TC-003", "Search returns results", "/search"),
            _case("TC-004", "Home page smoke", "/", priority="P0", defect=["failure: checkout button regression memory"]),
        ],
    )
    report = select_impacted_cases(
        plan,
        changed_paths=["/checkout"],
        changed_files=["src/auth/session.ts"],
    )
    selected = {case.id: case.selected for case in plan.test_cases}
    assert report.mode == "smart"
    assert selected == {"TC-001": True, "TC-002": True, "TC-003": False, "TC-004": True}
    assert report.selected_count == 3 and report.skipped_count == 1
    by_id = {item.case_id: item for item in report.items}
    assert any("Affected route" in reason for reason in by_id["TC-001"].reasons)
    assert any("Changed file match" in reason for reason in by_id["TC-002"].reasons)
    assert any("Past defect memory" in reason for reason in by_id["TC-004"].reasons)
    assert plan.test_cases[2].selected is False


def test_smart_selection_falls_back_to_p0_or_first_case() -> None:
    plan = TestPlan(
        product="pr",
        target_url="https://example.test/",
        test_cases=[
            _case("TC-001", "Search returns results", "/search", priority="P2"),
            _case("TC-002", "Home page smoke", "/", priority="P0"),
        ],
    )
    report = select_impacted_cases(plan, changed_files=["src/utils/format.ts"])
    assert report.selected_count == 1
    assert plan.test_cases[1].selected is True
    assert "fell back to P0" in report.summary


def test_selection_can_be_disabled_or_all_without_diff() -> None:
    plan = TestPlan(product="pr", target_url="https://example.test/", test_cases=[_case("TC-001", "Search", "/search")])
    disabled = select_impacted_cases(plan, changed_paths=["/search"], config={"smart_selection": False})
    assert disabled.mode == "all" and plan.test_cases[0].selected is True
    no_diff = select_impacted_cases(
        TestPlan(product="web", target_url="https://example.test/", test_cases=[_case("TC-002", "Search", "/search")]),
    )
    assert no_diff.mode == "all"
