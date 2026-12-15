from __future__ import annotations

from zentriq.agents import fallback_plan
from zentriq.scaffolder import export_bundle, generate_markdown, generate_pytest_suite


def test_generated_pytest_suite_is_valid_python(snapshot):
    plan = fallback_plan(snapshot, role_or_state="guest")
    code = generate_pytest_suite(plan)
    compile(code, "test_zentriq_suite.py", "exec")
    assert "BASE_URL = 'https://staging.example.com/login'" in code
    assert "def _loc(page: Page, strategy: str, target: str):" in code
    assert "for role in ('button', 'link', 'tab', 'menuitem'):" in code
    for tc in plan.test_cases:
        assert tc.id.lower().replace("-", "_") in code


def test_guardrail_blocked_cases_are_skipped(snapshot):
    plan = fallback_plan(snapshot, role_or_state="guest")
    plan.test_cases[1].status = "BLOCKED"
    plan.test_cases[1].actual_result = "Destructive/irreversible action blocked by Zentriq guardrails"
    code = generate_pytest_suite(plan)
    assert "guardrail: destructive action requires manual approval" in code


def test_markdown_contains_every_case(snapshot):
    plan = fallback_plan(snapshot, role_or_state="guest")
    md = generate_markdown(plan, {"generated_at": "now", "via": "deterministic"})
    for tc in plan.test_cases:
        assert tc.id in md
    assert "## Test cases" in md
    assert "## Telemetry triage" in md


def test_bundle_layout(tmp_path, snapshot):
    plan = fallback_plan(snapshot, role_or_state="guest")
    export_bundle(plan, tmp_path)
    assert (tmp_path / "specs" / "test_plan.md").exists()
    assert (tmp_path / "tests" / "test_zentriq_suite.py").exists()
    assert (tmp_path / ".github" / "workflows" / "zentriq.yml").exists()
    assert (tmp_path / "pytest.ini").exists()
    workflow = (tmp_path / ".github" / "workflows" / "zentriq.yml").read_text(encoding="utf-8")
    assert "playwright install --with-deps chromium" in workflow
    assert "actions/upload-artifact@v4" in workflow
