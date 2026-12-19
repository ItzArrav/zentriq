from __future__ import annotations

from zentriq.agents import (
    _ensure_changed_paths,
    _ensure_mobile_check,
    _fit_plan,
    _normalise,
    fallback_plan,
    heuristic_heal,
)
from zentriq.executor import resolve_viewport
from zentriq.llm import sanitize_strict_schema
from zentriq.schemas import HealPatch, PlannerOutput, TestPlan
from zentriq.schemas import TestCase as Case


def _walk_objects(schema: dict):
    if isinstance(schema, dict):
        if schema.get("type") == "object" and "properties" in schema:
            yield schema
        for value in schema.values():
            yield from _walk_objects(value)


def test_strict_schema_is_openai_compatible():
    schema = sanitize_strict_schema(PlannerOutput.model_json_schema())
    objects = list(_walk_objects(schema))
    assert objects, "expected nested object definitions"
    for node in objects:
        assert node["additionalProperties"] is False
        assert set(node["required"]) == set(node["properties"])
        assert "default" not in node
    assert "$defs" in schema


def test_fallback_plan_is_grounded_and_prioritised(snapshot):
    plan = fallback_plan(snapshot, role_or_state="guest")
    assert plan.target_url == snapshot["url"]
    assert 8 <= len(plan.test_cases) <= 20
    assert any(tc.action_type == "smoke_check" and tc.priority == "P0" for tc in plan.test_cases)

    allowed_targets = {
        el.get(key, "")
        for el in snapshot["elements"]
        for key in ("name", "label", "placeholder", "text", "test_id")
    } | {snapshot["url"]}

    for tc in plan.test_cases:
        if tc.locator_strategy in ("none", "url"):
            assert tc.target_locator in ("", snapshot["url"]) or tc.action_type == "verify_navigation"
        else:
            assert tc.target_locator in allowed_targets, f"ungrounded locator {tc.target_locator!r}"
        assert tc.expected_result and "works properly" not in tc.expected_result.lower()


def test_fallback_plan_includes_telemetry_regression(snapshot):
    plan = fallback_plan(snapshot, role_or_state="guest")
    regression = [tc for tc in plan.test_cases if tc.action_type == "verify_error_handling"]
    assert regression, "console/network telemetry must produce regression cases"
    assert plan.telemetry_triage
    assert plan.testability_findings


def test_normalise_keeps_distinct_boundary_cases(snapshot):
    plan = fallback_plan(snapshot, role_or_state="guest")
    before = len(plan.test_cases)
    plan = _normalise(plan, 30)
    assert len(plan.test_cases) == before, "dedupe must not collapse different techniques on one field"
    assert [tc.id for tc in plan.test_cases] == [f"TC-{i:03d}" for i in range(1, before + 1)]


def test_normalise_trims_to_max_cases(snapshot):
    plan = fallback_plan(snapshot, role_or_state="guest")
    plan = _normalise(plan, 4)
    assert len(plan.test_cases) == 4
    assert all(tc.priority in ("P0", "P1") for tc in plan.test_cases)


def test_heuristic_heal_finds_renamed_button():
    tc = Case(
        id="TC-001",
        priority="P1",
        category="Functional",
        technique="Primary journey",
        role_or_state="guest",
        title="Click sign in",
        preconditions="",
        test_data="",
        steps=["click"],
        action_type="click_element",
        locator_strategy="role",
        target_locator="Sign In",
        expected_result="Navigates",
    )
    patch = heuristic_heal(tc, [{"name": "Log in", "text": "Log in", "label": "", "placeholder": "", "test_id": ""}])
    assert isinstance(patch, HealPatch)
    assert patch and patch.can_heal and patch.target_locator == "Log in"


def test_heuristic_heal_rejects_identical_target():
    tc = Case(
        id="TC-001",
        priority="P1",
        category="Functional",
        technique="Primary journey",
        role_or_state="guest",
        title="Click sign in",
        preconditions="",
        test_data="",
        steps=["click"],
        action_type="click_element",
        locator_strategy="role",
        target_locator="Sign in",
        expected_result="Navigates",
    )
    assert heuristic_heal(tc, [{"name": "Sign in", "text": "Sign in", "label": "", "placeholder": "", "test_id": ""}]) is None


def test_mobile_check_is_added_once():
    plan = TestPlan(target_url="https://example.com")
    _ensure_mobile_check(plan)
    _ensure_mobile_check(plan)
    assert len(plan.test_cases) == 1
    case = plan.test_cases[0]
    assert case.action_type == "mobile_check"
    assert case.locator_strategy == "none"
    assert case.priority == "P1"


def test_changed_paths_become_same_origin_cases():
    plan = TestPlan(target_url="https://example.com/app")
    _ensure_changed_paths(
        plan,
        "https://example.com/app",
        ["/checkout", "https://evil.example/x", "/checkout#section", "/cart"],
    )
    targets = [c.target_locator for c in plan.test_cases]
    assert targets == ["https://example.com/checkout", "https://example.com/cart"]
    assert all(c.action_type == "verify_navigation" for c in plan.test_cases)


def test_mobile_check_survives_tight_case_limit(snapshot):
    plan = fallback_plan(snapshot, role_or_state="guest")
    fitted = _fit_plan(plan, 3, "mobile", None, snapshot)
    assert len(fitted.test_cases) <= 3
    assert any(c.action_type == "mobile_check" for c in fitted.test_cases)


def test_changed_routes_survive_tight_case_limit(snapshot):
    plan = fallback_plan(snapshot, role_or_state="guest")
    fitted = _fit_plan(plan, 3, "pr", ["/checkout"], snapshot)
    assert len(fitted.test_cases) <= 3
    assert any("Changed route" in c.title for c in fitted.test_cases)


def test_product_knowledge_search():
    from zentriq.knowledge import search

    hits = search('workspace quotas api keys members', 4)
    assert hits
    assert any('Settings' in hit['title'] or 'quota' in hit['text'].lower() for hit in hits)
    modes = search('mobile tap targets and voice audio', 4)
    assert modes


def test_mobile_check_uses_selected_device_viewport():
    plan = TestPlan(target_url="https://example.com")
    _ensure_mobile_check(plan, {"width": 1488, "height": 2266})
    case = plan.test_cases[0]
    assert "1488x2266" in case.title
    assert "1488x2266" in case.expected_result
    assert any("1488x2266" in step for step in case.steps)
    assert "390x844" not in case.expected_result


def test_resolve_viewport_falls_back_to_mobile_default():
    assert resolve_viewport({"width": 412, "height": 915}) == {"width": 412, "height": 915}
    assert resolve_viewport(None) == {"width": 390, "height": 844}
