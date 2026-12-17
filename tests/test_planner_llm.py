from __future__ import annotations

import json

from zentriq.agents import plan_tests, propose_heal
from zentriq.llm import LLMClient, LLMResponse
from zentriq.schemas import TestCase


class FakeLLM(LLMClient):
    """Deterministic stand-in for OpenRouter, exercising the real parsing path."""

    def __init__(self, payload: dict) -> None:
        super().__init__()
        self.payload = payload
        self.calls: list[dict] = []

    @property
    def enabled(self) -> bool:  # type: ignore[override]
        return True

    async def chat(self, **kwargs):  # type: ignore[override]
        self.calls.append(kwargs)
        return LLMResponse(
            content=json.dumps(self.payload),
            model="fake/model",
            tokens_in=120,
            tokens_out=400,
            cost_usd=0.0004,
            via="json_schema",
        )


def _case(case_id: str, locator: str, priority: str = "P1") -> dict:
    return {
        "id": case_id,
        "priority": priority,
        "category": "Functional",
        "technique": "Smoke",
        "role_or_state": "guest",
        "title": f"Check {locator}",
        "preconditions": "loaded",
        "test_data": "",
        "steps": ["open", "assert"],
        "action_type": "click_element",
        "locator_strategy": "text",
        "target_locator": locator,
        "expected_result": "URL changes to /dashboard",
        "automation_notes": "",
    }


async def test_plan_tests_uses_llm_output_and_reports_usage(snapshot):
    payload = {
        "target_url": snapshot["url"],
        "role_or_state": "guest",
        "application_summary": "Login app",
        "risk_areas": ["auth"],
        "telemetry_triage": [],
        "testability_findings": [],
        "test_cases": [_case("C1", "Sign in", "P0"), _case("C2", "Forgot password", "P2")],
    }
    client = FakeLLM(payload)
    plan, usage, used_llm = await plan_tests(snapshot, max_cases=10, client=client)

    assert used_llm is True
    assert [tc.id for tc in plan.test_cases] == ["TC-001", "TC-002"]
    assert plan.test_cases[0].priority == "P0"
    assert usage["tokens_in"] == 120 and usage["tokens_out"] == 400
    assert usage["cost_usd"] == 0.0004
    assert client.calls[0]["schema_name"] == "zentriq_test_plan"
    assert client.calls[0]["schema"]["additionalProperties"] is False


async def test_plan_tests_drops_ungrounded_cases(snapshot):
    payload = {
        "target_url": snapshot["url"],
        "role_or_state": "guest",
        "application_summary": "Login app",
        "risk_areas": [],
        "telemetry_triage": [],
        "testability_findings": [],
        "test_cases": [_case("C1", "Sign in"), _case("C2", "", "P2")],
    }
    plan, _, _ = await plan_tests(snapshot, max_cases=10, client=FakeLLM(payload))
    assert len(plan.test_cases) == 1, "cases without a grounded locator must be discarded"


async def test_plan_tests_falls_back_when_llm_returns_garbage(snapshot):
    plan, usage, used_llm = await plan_tests(snapshot, max_cases=8, client=FakeLLM({"nope": True}))
    assert used_llm is False
    assert plan.test_cases, "deterministic fallback must still produce a plan"
    assert "fallback" in plan.application_summary.lower()


async def test_healer_applies_llm_patch():
    tc = TestCase(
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
    client = FakeLLM(
        {
            "can_heal": True,
            "locator_strategy": "text",
            "target_locator": "Log in",
            "reason": "button renamed",
        }
    )
    patch, usage = await propose_heal(tc, "locator not found", [{"text": "Log in"}], client=client)
    assert patch is not None and patch.can_heal
    assert patch.target_locator == "Log in"
    assert usage["tokens_out"] == 400


def _payload(url: str, cases: list[dict]) -> dict:
    return {
        "target_url": url,
        "role_or_state": "guest",
        "application_summary": "grounding test",
        "risk_areas": [],
        "telemetry_triage": [],
        "testability_findings": [],
        "test_cases": cases,
    }


async def test_fill_on_submit_button_is_converted_to_click(snapshot):
    case = dict(_case("C1", "Sign in", "P1"), action_type="fill_and_submit", test_data="abc")
    plan, _, _ = await plan_tests(snapshot, max_cases=10, client=FakeLLM(_payload(snapshot["url"], [case])))
    assert plan.test_cases[0].action_type == "click_element"


async def test_click_on_text_field_is_converted_to_fill(snapshot):
    case = dict(_case("C1", "you@company.com", "P1"), action_type="click_element")
    plan, _, _ = await plan_tests(snapshot, max_cases=10, client=FakeLLM(_payload(snapshot["url"], [case])))
    assert plan.test_cases[0].action_type == "fill_only"
    assert plan.test_cases[0].test_data


async def test_page_level_checks_are_deduplicated_and_unscoped(snapshot):
    def a11y(case_id: str, target: str) -> dict:
        return dict(
            _case(case_id, target, "P3"),
            action_type="accessibility_check",
            locator_strategy="placeholder",
        )

    plan, _, _ = await plan_tests(
        snapshot,
        max_cases=10,
        client=FakeLLM(_payload(snapshot["url"], [a11y("C1", "you@company.com"), a11y("C2", "Password")])),
    )
    a11y_cases = [c for c in plan.test_cases if c.action_type == "accessibility_check"]
    assert len(a11y_cases) == 1
    assert a11y_cases[0].locator_strategy == "none"
    assert a11y_cases[0].target_locator == ""


async def test_plan_tests_normalizes_minimal_llm_cases(snapshot):
    payload = _payload(
        snapshot["url"],
        [
            {
                "id": "TC001",
                "priority": "P0",
                "title": "Initial load smoke check",
                "steps": "Load the page",
                "expected_result": "Page loads with zero page errors",
            },
            {
                "id": "TC002",
                "priority": "P1",
                "title": "Sign in button",
                "action": "click",
                "target": "Sign in",
                "technique": "Primary journey",
                "expected_result": "No uncaught page errors",
            },
        ],
    )
    plan, usage, used_llm = await plan_tests(snapshot, max_cases=10, client=FakeLLM(payload))
    assert used_llm is True
    assert len(plan.test_cases) == 2
    smoke = next(c for c in plan.test_cases if c.title.startswith("Initial load"))
    assert smoke.action_type == "smoke_check"
    assert smoke.locator_strategy == "none"
    assert smoke.category == "Smoke"
    click = next(c for c in plan.test_cases if c.title == "Sign in button")
    assert click.action_type == "click_element"
    assert click.locator_strategy in ("role", "text", "label", "test_id")
    assert click.target_locator


async def test_planner_normalizes_partial_findings_and_triage(snapshot):
    payload = _payload(
        snapshot["url"],
        [
            {
                "id": "TC001",
                "priority": "P0",
                "title": "Initial load smoke check",
                "action": "smoke",
                "expected_result": "Page loads cleanly",
            }
        ],
    )
    payload["testability_findings"] = [
        {"area": "Locator hygiene", "issue": "Duplicate names on nav links", "impact": "Ambiguous locators"},
        "not-a-dict",
    ]
    payload["telemetry_triage"] = [
        {"source": "console", "signal": "401 on /api/session", "likely_cause": "expired session"},
        "garbage",
    ]
    plan, usage, used_llm = await plan_tests(snapshot, max_cases=5, client=FakeLLM(payload))
    assert used_llm is True
    assert plan.testability_findings and plan.testability_findings[0].fix_recommendation == ""
    assert plan.telemetry_triage and plan.telemetry_triage[0].classification == "potential_flakiness"
    assert plan.test_cases


async def test_ungrounded_locator_is_dropped(snapshot):
    plan, _, _ = await plan_tests(
        snapshot, max_cases=10, client=FakeLLM(_payload(snapshot["url"], [_case("C1", "Ghost button")]))
    )
    assert plan.test_cases == []
