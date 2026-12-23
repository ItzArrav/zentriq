"""Multi-sheet Excel deliverable: executive summary, results, defects, testability."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from .schemas import TestPlan

NAVY = "1F3864"
BLUE = "2F5597"
LIGHT = "EEF3FA"
WHITE = "FFFFFF"

THIN = Side(style="thin", color="D0D7E5")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def _title(ws: Worksheet, text: str, cell: str = "A1", size: int = 16) -> None:
    ws[cell] = text
    ws[cell].font = Font(size=size, bold=True, color=NAVY)


def _header_row(ws: Worksheet, row: int, headers: list[str], widths: list[int] | None = None) -> None:
    fill = PatternFill("solid", fgColor=NAVY)
    for col, header in enumerate(headers, start=1):
        cell = ws.cell(row=row, column=col, value=header)
        cell.fill = fill
        cell.font = Font(bold=True, color=WHITE, size=10)
        cell.alignment = Alignment(vertical="center", wrap_text=True)
        cell.border = BORDER
    ws.row_dimensions[row].height = 28
    if widths:
        for i, width in enumerate(widths, start=1):
            ws.column_dimensions[get_column_letter(i)].width = width


def _kv(ws: Worksheet, row: int, key: str, value: str, span: int = 3) -> None:
    k = ws.cell(row=row, column=1, value=key)
    k.font = Font(bold=True, color=BLUE, size=10)
    k.alignment = Alignment(vertical="top")
    v = ws.cell(row=row, column=2, value=value)
    v.alignment = Alignment(vertical="top", wrap_text=True)
    v.font = Font(size=10)
    if span > 1:
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=1 + span)


def _summary_sheet(ws: Worksheet, plan: TestPlan, meta: dict, last_row: int) -> None:
    ws.sheet_properties.tabColor = NAVY
    ws.sheet_view.showGridLines = False
    _title(ws, "ZENTRIQ", "A1", 22)
    _title(ws, "Autonomous AI QA & Test Engineering — Audit Report", "A2", 11)
    ws["A2"].font = Font(size=11, bold=False, color="44546A")

    row = 4
    _kv(ws, row, "Target URL", plan.target_url)
    row += 1
    _kv(ws, row, "Role / state", plan.role_or_state)
    row += 1
    _kv(ws, row, "Generated (UTC)", datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S"))
    row += 1
    _kv(ws, row, "Planner", f"{meta.get('model')} ({meta.get('via', 'n/a')})" if meta.get("model") else "deterministic planner (no LLM key)")
    row += 1
    _kv(ws, row, "Execution time", f"{meta.get('elapsed_sec', 0):.1f}s")
    row += 1
    _kv(ws, row, "LLM usage", f"{meta.get('tokens_in', 0)} in / {meta.get('tokens_out', 0)} out tokens · ${meta.get('cost_usd', 0):.4f}")
    row += 1
    _kv(ws, row, "Application summary", plan.application_summary or "n/a", span=5)
    ws.row_dimensions[row].height = 55
    row += 1
    _kv(ws, row, "Risk areas", "; ".join(plan.risk_areas) or "n/a", span=5)
    ws.row_dimensions[row].height = 42
    row += 2

    metrics_header = row
    _header_row(ws, metrics_header, ["Metric", "Value"], [26, 16])
    metrics = [
        ("PASS", f"=COUNTIF('Test Cases & Results'!N2:N{last_row},\"PASS\")"),
        ("FAIL", f"=COUNTIF('Test Cases & Results'!N2:N{last_row},\"FAIL\")"),
        ("BLOCKED", f"=COUNTIF('Test Cases & Results'!N2:N{last_row},\"BLOCKED\")"),
        ("NOT RUN", f"=COUNTIF('Test Cases & Results'!N2:N{last_row},\"NOT_RUN\")"),
        ("TOTAL", f"=COUNTA('Test Cases & Results'!A2:A{last_row})"),
    ]
    for i, (label, formula) in enumerate(metrics, start=1):
        r = metrics_header + i
        c1 = ws.cell(row=r, column=1, value=label)
        c2 = ws.cell(row=r, column=2, value=formula)
        c1.font = Font(bold=True, size=10)
        c2.font = Font(size=10, bold=True)
        c2.alignment = Alignment(horizontal="center")
        for c in (c1, c2):
            c.border = BORDER
        if label == "PASS":
            c2.fill = PatternFill("solid", fgColor="C6EFCE")
        elif label == "FAIL":
            c2.fill = PatternFill("solid", fgColor="FFC7CE")
        elif label == "BLOCKED":
            c2.fill = PatternFill("solid", fgColor="FFEB9C")

    chart = BarChart()
    chart.type = "col"
    chart.style = 10
    chart.title = "Execution outcome"
    chart.y_axis.title = "Test cases"
    chart.height = 7.5
    chart.width = 14
    data = Reference(ws, min_col=2, min_row=metrics_header, max_row=metrics_header + 4)
    cats = Reference(ws, min_col=1, min_row=metrics_header + 1, max_row=metrics_header + 4)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.legend = None
    ws.add_chart(chart, f"D{metrics_header}")

    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 34
    for col in "CDEF":
        ws.column_dimensions[col].width = 18


def _results_sheet(ws: Worksheet, plan: TestPlan) -> int:
    headers = [
        "ID",
        "Priority",
        "Category",
        "Technique",
        "Role/State",
        "Title",
        "Action",
        "Strategy",
        "Target Locator",
        "Test Data",
        "Preconditions",
        "Steps",
        "Expected Result",
        "Status",
        "Healed",
        "Actual Result",
        "Screenshot",
    ]
    widths = [9, 9, 15, 22, 14, 40, 20, 12, 24, 20, 28, 46, 44, 11, 9, 52, 26]
    _header_row(ws, 1, headers, widths)
    ws.sheet_properties.tabColor = BLUE
    ws.freeze_panes = "A2"

    for r, tc in enumerate(plan.test_cases, start=2):
        values = [
            tc.id,
            tc.priority,
            tc.category,
            tc.technique,
            tc.role_or_state,
            tc.title,
            tc.action_type,
            tc.locator_strategy,
            tc.target_locator,
            tc.test_data,
            tc.preconditions,
            "\n".join(f"{i}. {step}" for i, step in enumerate(tc.steps, start=1)),
            tc.expected_result,
            tc.status,
            "YES" if tc.healed else "",
            tc.actual_result,
            Path(tc.screenshot_path).name if tc.screenshot_path else "",
        ]
        for c, value in enumerate(values, start=1):
            cell = ws.cell(row=r, column=c, value=value)
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.font = Font(size=9)
            cell.border = BORDER
        ws.row_dimensions[r].height = 58

    last_row = max(2, len(plan.test_cases) + 1)
    ws.auto_filter.ref = f"A1:Q{last_row}"

    green = PatternFill("solid", fgColor="C6EFCE")
    red = PatternFill("solid", fgColor="FFC7CE")
    amber = PatternFill("solid", fgColor="FFEB9C")
    grey = PatternFill("solid", fgColor="EDEDED")
    ws.conditional_formatting.add(f"N2:N{last_row}", CellIsRule(operator="equal", formula=['"PASS"'], fill=green))
    ws.conditional_formatting.add(f"N2:N{last_row}", CellIsRule(operator="equal", formula=['"FAIL"'], fill=red))
    ws.conditional_formatting.add(f"N2:N{last_row}", CellIsRule(operator="equal", formula=['"BLOCKED"'], fill=amber))
    ws.conditional_formatting.add(f"N2:N{last_row}", CellIsRule(operator="equal", formula=['"NOT_RUN"'], fill=grey))
    ws.conditional_formatting.add(f"O2:O{last_row}", CellIsRule(operator="equal", formula=['"YES"'], fill=PatternFill("solid", fgColor="DDEBF7")))
    return last_row


def _defects_sheet(ws: Worksheet, plan: TestPlan) -> None:
    headers = [
        "Case",
        "Priority",
        "Source",
        "Signal / Title",
        "Classification",
        "Likely cause / Actual result",
        "Recommended action / Next step",
        "Screenshot",
    ]
    _header_row(ws, 1, headers, [10, 9, 16, 44, 22, 56, 52, 24])
    ws.sheet_properties.tabColor = "C00000"
    ws.freeze_panes = "A2"

    row = 2
    for item in plan.telemetry_triage:
        values = [
            "TELEMETRY",
            "",
            item.source,
            item.signal,
            item.classification.replace("_", " "),
            item.likely_cause,
            item.recommended_action,
            "",
        ]
        for c, value in enumerate(values, start=1):
            cell = ws.cell(row=row, column=c, value=value)
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.font = Font(size=9)
            cell.border = BORDER
        row += 1

    for tc in plan.test_cases:
        if tc.status != "FAIL":
            continue
        values = [
            tc.id,
            tc.priority,
            tc.category,
            tc.title,
            "confirmed failure",
            tc.actual_result,
            f"Reproduce manually, fix the underlying defect, then re-run {tc.id}.",
            Path(tc.screenshot_path).name if tc.screenshot_path else "",
        ]
        for c, value in enumerate(values, start=1):
            cell = ws.cell(row=row, column=c, value=value)
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.font = Font(size=9)
            cell.border = BORDER
        row += 1

    if row == 2:
        ws.cell(row=2, column=1, value="No defects captured in this run.")
        ws.cell(row=2, column=1).font = Font(italic=True, color="44546A")


def _testability_sheet(ws: Worksheet, plan: TestPlan, snapshot: dict) -> None:
    headers = ["Area", "Issue", "Impact", "Fix recommendation"]
    _header_row(ws, 1, headers, [22, 60, 50, 60])
    ws.sheet_properties.tabColor = "7030A0"
    ws.freeze_panes = "A2"

    row = 2
    for finding in plan.testability_findings:
        values = [finding.area, finding.issue, finding.impact, finding.fix_recommendation]
        for c, value in enumerate(values, start=1):
            cell = ws.cell(row=row, column=c, value=value)
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.font = Font(size=9)
            cell.border = BORDER
        row += 1

    if row == 2:
        ws.cell(row=2, column=1, value="No testability findings recorded.")
        ws.cell(row=2, column=1).font = Font(italic=True, color="44546A")
        row = 3

    a11y = snapshot.get("a11y", {}) if snapshot else {}
    row += 2
    ws.cell(row=row, column=1, value="Snapshot signals").font = Font(bold=True, color=NAVY, size=11)
    row += 1
    signals = [
        ("Interactive controls", a11y.get("interactive_count", "n/a")),
        ("Controls without accessible name", a11y.get("unnamed_controls", "n/a")),
        ("Duplicate accessible names", ", ".join(a11y.get("duplicate_names", [])) or "none"),
        ("H1 elements", a11y.get("h1_count", "n/a")),
        ("Images missing alt", a11y.get("images_missing_alt", "n/a")),
        ("data-testid coverage", f"{a11y.get('testid_coverage', 'n/a')}%"),
        ("Console errors", len(snapshot.get("console_errors", [])) if snapshot else 0),
        ("Failed requests", len(snapshot.get("failed_requests", [])) if snapshot else 0),
    ]
    for label, value in signals:
        ws.cell(row=row, column=1, value=label).font = Font(size=9, bold=True)
        ws.cell(row=row, column=2, value=str(value)).font = Font(size=9)
        row += 1

    audit = plan.site_audit
    if audit is not None:
        row += 2
        counts = audit.counts or {}
        ws.cell(
            row,
            column=1,
            value=(
                f"Site audit — score {audit.score}/100 "
                f"({counts.get('pass', 0)} pass, {counts.get('warn', 0)} warn, "
                f"{counts.get('fail', 0)} fail, {counts.get('info', 0)} info)"
            ),
        ).font = Font(bold=True, color=NAVY, size=11)
        row += 1
        lh = audit.lighthouse
        if lh is not None and lh.available:
            scores = ", ".join(f"{key} {value:.0f}" for key, value in lh.scores.items())
            metrics = " | ".join(
                f"{key}={value}"
                for key, value in lh.metrics.items()
                if key not in ("duration_ms",) and value is not None
            )
            ws.cell(row=row, column=1, value="Lighthouse mobile scores").font = Font(size=9, bold=True)
            ws.cell(row=row, column=2, value=scores).font = Font(size=9)
            ws.cell(row=row, column=3, value=f"Trace {lh.fetched_at}").font = Font(size=9)
            row += 1
            if metrics:
                ws.cell(row=row, column=1, value="Lighthouse metrics").font = Font(size=9, bold=True)
                ws.cell(row=row, column=2, value=metrics).font = Font(size=9)
                row += 1
        elif lh is not None and lh.error:
            ws.cell(row=row, column=1, value="Lighthouse trace").font = Font(size=9, bold=True)
            ws.cell(row=row, column=2, value=lh.error).font = Font(size=9)
            row += 1
        for check in audit.checks:
            values = [
                check.category.title(),
                f"[{check.status}] {check.title}",
                check.detail or check.evidence or "—",
                check.fix or "—",
            ]
            for col, value in enumerate(values, start=1):
                cell = ws.cell(row=row, column=col, value=value)
                cell.alignment = Alignment(vertical="top", wrap_text=True)
                cell.font = Font(size=9)
                cell.border = BORDER
            row += 1


def generate_report(plan: TestPlan, out_path: Path, *, meta: dict, snapshot: dict | None = None) -> Path:
    wb = Workbook()
    wb.properties.title = f"Zentriq audit — {plan.target_url}"
    wb.properties.subject = "Autonomous AI QA audit report"
    wb.properties.creator = "Zentriq"
    summary = wb.active
    summary.title = "Executive Summary"
    results = wb.create_sheet("Test Cases & Results")
    defects = wb.create_sheet("Defects & Telemetry")
    testability = wb.create_sheet("Testability Audit")

    last_row = _results_sheet(results, plan)
    _summary_sheet(summary, plan, meta, last_row)
    _defects_sheet(defects, plan)
    _testability_sheet(testability, plan, snapshot or {})

    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)
    return out_path
