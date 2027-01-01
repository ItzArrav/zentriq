"""Phase 5: evaluation matcher/metrics on seeded fixtures (no LLM)."""

from __future__ import annotations

import pytest

from zentriq.code_review import evaluate_findings, summarize_eval

pytestmark = pytest.mark.api


def test_evaluate_findings_recall_precision_and_line_window() -> None:
    expected = [
        {"file": "auth/login.py", "line": 5, "category": "injection"},
        {"file": "jobs/worker.py", "line": 4, "category": "error_handling"},
        {"file": "core/counter.py", "line": 5, "category": "race"},
    ]
    findings = [
        {"id": "a", "file": "auth/login.py", "line": 6, "category": "sql_injection"},
        {"id": "b", "file": "jobs/worker.py", "line": 4, "category": "error_handling"},
        {"id": "c", "file": "utils/other.py", "line": 1, "category": "bug"},
    ]
    result = evaluate_findings(expected, findings)
    assert result["matched"] == 2
    assert result["recall"] == pytest.approx(2 / 3, abs=0.001)
    assert result["false_positives"] == 1
    assert result["precision"] == pytest.approx(2 / 3, abs=0.001)
    assert result["exact_line"] == 1


def test_evaluate_clean_case_and_summary() -> None:
    clean = evaluate_findings([], [{"id": "x", "file": "a.py", "line": 1, "category": "bug"}])
    assert clean["false_positives"] == 1 and clean["precision"] == 0.0
    summary = summarize_eval(
        [
            {"expected": 2, "matched": 2, "emitted": 2, "false_positives": 0, "exact_line": 2},
            {"expected": 1, "matched": 0, "emitted": 1, "false_positives": 1, "exact_line": 0},
        ]
    )
    assert summary["cases"] == 2
    assert summary["recall"] == pytest.approx(2 / 3, abs=0.001)
    assert summary["false_positives_per_pr"] == 0.5
    assert summary["exact_line_rate"] == 1.0
