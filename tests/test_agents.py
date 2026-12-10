from __future__ import annotations

from zentriq.agents import _normalise, fallback_plan, heuristic_heal
from zentriq.llm import sanitize_strict_schema
from zentriq.schemas import HealPatch, PlannerOutput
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
