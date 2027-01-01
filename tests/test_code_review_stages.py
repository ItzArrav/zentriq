"""Phases 2-4: specialist stages, validator, synthesis, gate, QA promotion."""

from __future__ import annotations

import json

import pytest

from zentriq.code_review import (
    CodeFinding,
    code_gate_for,
    dedupe_and_rank,
    missing_coverage_cases,
    promote_cases_for_findings,
    run_code_review,
)
from zentriq.llm import LLMClient, LLMResponse
from zentriq.pr_report import combined_gate
from zentriq.schemas import TestCase

pytestmark = pytest.mark.api

SQL_PATCH = (
    "@@ -0,0 +1,6 @@\n"
    "+import sqlite3\n"
    "+\n"
    "+def find_user(db, user_id):\n"
    "+    cur = db.cursor()\n"
    "+    cur.execute(f\"SELECT * FROM users WHERE id = {user_id}\")\n"
    "+    return cur.fetchone()\n"
)


class StubClient(LLMClient):
    """Routes canned payloads by stage marker in the system prompt."""

    def __init__(self, payloads: dict[str, list[dict]], fail_stage: str = "") -> None:
        super().__init__()
        self.payloads = payloads
        self.fail_stage = fail_stage

    @property
    def enabled(self) -> bool:  # type: ignore[override]
        return True

    async def chat(self, **kwargs):  # type: ignore[override]
        system = kwargs.get("system", "")
        for marker, stage in (("security reviewer", "security"), ("code-quality reviewer", "code_quality"), ("error-handling reviewer", "error_handling")):
            if marker in system:
                if stage == self.fail_stage:
                    raise RuntimeError("provider exploded")
                return LLMResponse(
                    content=json.dumps({"findings": self.payloads.get(stage, [])}),
                    model="stub/model",
                    tokens_in=100,
                    tokens_out=200,
                    cost_usd=0.001,
                    via="json_schema",
                )
        return LLMResponse(content='{"findings": []}', model="stub/model", tokens_in=1, tokens_out=1, cost_usd=0.0)


def _fetcher(files: list[dict]):
    async def _fetch(repo: str, pr_number: int) -> list[dict]:
        return files

    return _fetch


def _sql_files() -> list[dict]:
    return [
        {"filename": "auth/login.py", "status": "added", "patch": SQL_PATCH, "previous_filename": None},
        {
            "filename": "auth/test_login.py",
            "status": "added",
            "patch": "@@ -0,0 +1,2 @@\n+def test_find_user():\n+    pass\n",
            "previous_filename": None,
        },
    ]


async def test_security_stage_keeps_grounded_and_drops_hallucinated() -> None:
    payloads = {
        "security": [
            {
                "file": "auth/login.py",
                "line_start": 5,
                "category": "injection",
                "severity": "high",
                "confidence": 0.9,
                "issue": "SQL injection via f-string",
                "fix": "Use parameterized query",
                "evidence": 'cur.execute(f"SELECT * FROM users WHERE id = {user_id}")',
            },
            {
                "file": "auth/login.py",
                "line_start": 999,
                "category": "injection",
                "severity": "critical",
                "confidence": 0.99,
                "issue": "Hallucinated line",
                "fix": "n/a",
                "evidence": "this line does not exist anywhere",
            },
            {
                "file": "auth/login.py",
                "line_start": 4,
                "category": "bug",
                "severity": "low",
                "confidence": 0.9,
                "issue": "Wrong category for this stage",
                "fix": "n/a",
                "evidence": "cur = db.cursor()",
            },
        ]
    }
    report = await run_code_review(
        repo="o/r", pr_number=3, head_sha="abc",
        client=StubClient(payloads), fetcher=_fetcher(_sql_files()),
    )
    assert report["status"] == "completed"
    cats = [(f["category"], f["line"]) for f in report["findings"]]
    assert cats == [("injection", 5)]
    assert report["findings"][0]["evidence_exact"] is True
    assert report["meta"]["dropped_hallucinated"] >= 2


async def test_validator_snaps_line_from_exact_evidence() -> None:
    payloads = {
        "security": [
            {
                "file": "login.py",
                "line_start": 999,
                "category": "sql_injection",
                "severity": "high",
                "confidence": 0.8,
                "issue": "interpolated query",
                "fix": "parameterize",
                "evidence": 'cur.execute(f"SELECT * FROM users WHERE id = {user_id}")',
            }
        ]
    }
    report = await run_code_review(
        repo="o/r", pr_number=3, head_sha="abc",
        client=StubClient(payloads), fetcher=_fetcher(_sql_files()),
    )
    assert len(report["findings"]) == 1
    assert report["findings"][0]["line"] == 5
    assert report["findings"][0]["category"] == "injection"


async def test_failed_stage_yields_partial_report_not_crash() -> None:
    payloads = {
        "security": [
            {
                "file": "auth/login.py", "line_start": 5, "category": "injection",
                "severity": "high", "confidence": 0.9, "issue": "sqli", "fix": "parameterize",
                "evidence": 'cur.execute(f"SELECT * FROM users WHERE id = {user_id}")',
            }
        ]
    }
    report = await run_code_review(
        repo="o/r", pr_number=3, head_sha="abc",
        client=StubClient(payloads, fail_stage="code_quality"), fetcher=_fetcher(_sql_files()),
    )
    assert report["status"] == "partial"
    stages = {s["stage"]: s["status"] for s in report["stage_results"]}
    assert stages["security"] == "completed"
    assert stages["code_quality"] == "partial"
    assert any(f["category"] == "injection" for f in report["findings"])


async def test_missing_tests_stage_is_deterministic() -> None:
    files = [
        {"filename": "utils/pricing.py", "status": "added",
         "patch": "@@ -0,0 +1,2 @@\n+def tier(price):\n+    return 'pro' if price > 100 else 'free'\n", "previous_filename": None}
    ]
    report = await run_code_review(repo="o/r", pr_number=1, head_sha="x", fetcher=_fetcher(files))
    assert report["status"] == "completed"
    mt = [f for f in report["findings"] if f["category"] == "missing_tests"]
    assert len(mt) == 1 and mt[0]["file"] == "utils/pricing.py"
    assert mt[0]["suggested_case"]["route"] == "/"


def test_dedupe_merges_and_ranks() -> None:
    a = CodeFinding(id="1", file="a.py", line=3, category="injection", severity="medium", confidence=0.6, issue="query built with f-string", evidence="execute(f select)", evidence_exact=True, stages=["security"])
    b = CodeFinding(id="2", file="a.py", line=3, category="injection", severity="high", confidence=0.9, issue="query built with f-string", evidence="execute(f select)", evidence_exact=False, stages=["security"])
    ranked = dedupe_and_rank([a, b], set())
    assert len(ranked) == 1
    assert ranked[0].severity == "high" and ranked[0].confidence == 0.9
    assert ranked[0].score > 60


def test_gate_table_shadow_vs_enforce() -> None:
    critical = CodeFinding(id="1", file="a.py", line=1, category="auth", severity="critical", confidence=0.9, issue="x")
    gate, reasons = code_gate_for([critical])
    assert gate == "BLOCKED" and reasons
    assert combined_gate("PASS", gate, "shadow") == "PASS"
    assert combined_gate("PASS", gate, "enforce") == "BLOCKED"
    assert combined_gate("BLOCKED", "PASS", "enforce") == "BLOCKED"
    low = CodeFinding(id="2", file="a.py", line=1, category="bug", severity="low", confidence=0.9, issue="x")
    assert code_gate_for([low])[0] == "PASS"


def _case(**kw) -> TestCase:
    base = dict(
        id="TC-001", priority="P3", category="Functional", technique="Smoke",
        role_or_state="guest", title="Login page loads", preconditions="",
        test_data="", steps=["open"], action_type="smoke_check",
        locator_strategy="url", target_locator="https://app.example.com/login",
        expected_result="loads", route="/login", tags=["auth"],
    )
    base.update(kw)
    return TestCase(**base)


def test_promotion_and_missing_coverage_cases() -> None:
    cases = [_case(), _case(id="TC-002", title="Pricing page", route="/pricing", target_locator="https://app.example.com/pricing")]
    report = {
        "findings": [
            {"id": "f1", "file": "app/auth/login.py", "line": 5, "category": "injection", "severity": "high", "confidence": 0.9, "issue": "sqli"},
            {"id": "f2", "file": "utils/pricing.py", "line": 1, "category": "missing_tests", "severity": "low", "confidence": 0.8, "issue": "no tests", "suggested_case": {"route": "/pricing", "title": "Verify pricing tier"}},
        ],
        "meta": {"risky_files": ["app/auth/login.py"]},
    }
    promoted = promote_cases_for_findings(cases, report)
    assert promoted >= 1
    assert cases[0].priority == "P0"  # high + risky file + route/token match

    generated = missing_coverage_cases(report, "https://app.example.com")
    assert len(generated) == 1
    assert generated[0].id == "CR-TC-001"
    assert generated[0].origin == "code_review"
    assert generated[0].selected is True
    assert generated[0].target_locator == "https://app.example.com/pricing"
    # absence of a report must be a no-op (legacy selection preserved)
    assert missing_coverage_cases(None, "https://app.example.com") == []
    untouched = [_case()]
    assert promote_cases_for_findings(untouched, None) == 0
    assert untouched[0].priority == "P3"
