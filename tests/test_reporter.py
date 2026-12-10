from __future__ import annotations

from openpyxl import load_workbook

from zentriq.agents import fallback_plan
from zentriq.reporter import generate_report


def test_report_has_all_sheets_and_formulas(tmp_path, snapshot):
    plan = fallback_plan(snapshot, role_or_state="guest")
    plan.test_cases[0].status = "PASS"
    plan.test_cases[1].status = "FAIL"
    plan.test_cases[1].actual_result = "AssertionError: boom"
    plan.test_cases[1].screenshot_path = "tc-002.png"
    plan.test_cases[2].status = "BLOCKED"

    out = generate_report(plan, tmp_path / "report.xlsx", meta={"elapsed_sec": 12.3, "via": "deterministic"}, snapshot=snapshot)

    wb = load_workbook(out)
    assert wb.sheetnames == [
        "Executive Summary",
        "Test Cases & Results",
        "Defects & Telemetry",
        "Testability Audit",
    ]

    summary = wb["Executive Summary"]
    formulas = [c.value for row in summary.iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith("=")]
    assert any("COUNTIF" in f for f in formulas)

    results = wb["Test Cases & Results"]
    assert results.max_row == len(plan.test_cases) + 1
    assert results["A1"].value == "ID"
    header = [c.value for c in results[1]]
    assert "Status" in header and "Screenshot" in header

    defects = wb["Defects & Telemetry"]
    assert defects.max_row >= 2
    values = " ".join(str(c.value) for row in defects.iter_rows() for c in row if c.value)
    assert "AssertionError: boom" in values

    testability = wb["Testability Audit"]
    assert testability.max_row >= 2
