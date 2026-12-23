"""Execute the generated pytest suite and map results back to Zentriq cases."""

from __future__ import annotations

import asyncio
import os
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

from .schemas import TestPlan


def _suite_file(plan: TestPlan, run_dir: Path) -> Path:
    name = "test_zentriq_http.py" if plan.product in ("api", "voice") else "test_zentriq_suite.py"
    return run_dir / "tests" / name


def _restrict_expr(plan: TestPlan, case_ids: list[str]) -> str | None:
    known = {tc.id.lower().replace("-", "_"): tc.id for tc in plan.test_cases}
    selected = []
    for raw in case_ids:
        token = str(raw).strip().lower().replace("-", "_")
        token = token.replace("_", "_")
        if token not in known:
            raise ValueError(f"Unknown case id: {raw}")
        selected.append(token)
    if not selected:
        return None
    return " or ".join(dict.fromkeys(selected))


def _parse_junit(path: Path, plan: TestPlan) -> list[dict]:
    if not path.exists():
        return []
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError:
        return []
    tests: list[dict] = []
    for node in root.iter("testcase"):
        name = node.attrib.get("name", "")
        lowered = name.lower()
        case_id = ""
        for tc in plan.test_cases:
            token = tc.id.lower().replace("-", "_")
            if token and token in lowered:
                case_id = tc.id
                break
        status = "passed"
        message = ""
        for child in list(node):
            tag = child.tag.split("}")[-1]
            if tag in ("failure", "error"):
                status = "failed" if tag == "failure" else "error"
                message = (child.attrib.get("message") or (child.text or "")).strip()[:600]
                break
            if tag == "skipped":
                status = "skipped"
                message = (child.attrib.get("message") or (child.text or "")).strip()[:300]
                break
        try:
            time_ms = int(float(node.attrib.get("time", "0")) * 1000)
        except ValueError:
            time_ms = 0
        tests.append(
            {
                "name": name,
                "case_id": case_id,
                "status": status,
                "duration_ms": time_ms,
                "message": message,
            }
        )
    return tests


async def run_generated_suite(
    plan: TestPlan,
    run_dir: Path,
    *,
    case_ids: list[str] | None = None,
    timeout: float = 180.0,
) -> dict:
    """Run the exported suite in a subprocess and return structured results."""
    suite = _suite_file(plan, run_dir)
    if not suite.exists():
        return {
            "status": "missing",
            "error": f"Generated test file not found: {suite.name}",
            "suite": str(suite),
            "tests": [],
            "counts": {"passed": 0, "failed": 0, "error": 0, "skipped": 0, "total": 0},
        }
    try:
        expr = _restrict_expr(plan, case_ids or [])
    except ValueError as exc:
        return {
            "status": "failed",
            "error": str(exc),
            "suite": str(suite),
            "tests": [],
            "counts": {"passed": 0, "failed": 0, "error": 0, "skipped": 0, "total": 0},
        }

    started = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="zentriq-suite-") as tmp:
        junit = Path(tmp) / "junit.xml"
        args = [
            sys.executable,
            "-m",
            "pytest",
            str(suite),
            "-q",
            "-p",
            "no:cacheprovider",
            "--disable-warnings",
            "--junitxml",
            str(junit),
        ]
        if expr:
            args += ["-k", expr]
        env = os.environ.copy()
        env.setdefault("PYTHONUNBUFFERED", "1")
        try:
            proc = await asyncio.create_subprocess_exec(
                *args,
                cwd=str(run_dir),
                env=env,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
            )
        except FileNotFoundError as exc:
            return {
                "status": "error",
                "error": f"Could not start pytest: {exc}",
                "suite": str(suite),
                "tests": [],
                "counts": {"passed": 0, "failed": 0, "error": 0, "skipped": 0, "total": 0},
            }
        try:
            stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=timeout)
            timed_out = False
        except TimeoutError:
            timed_out = True
            proc.kill()
            stdout, _ = await proc.communicate()
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        output = (stdout or b"").decode("utf-8", errors="replace")
        if timed_out:
            return {
                "status": "timeout",
                "error": f"Suite run exceeded {timeout:.0f}s and was stopped.",
                "suite": str(suite),
                "duration_ms": elapsed_ms,
                "output_tail": output[-2000:],
                "tests": [],
                "counts": {"passed": 0, "failed": 0, "error": 0, "skipped": 0, "total": 0},
            }
        tests = _parse_junit(junit, plan)
        counts = {"passed": 0, "failed": 0, "error": 0, "skipped": 0, "total": len(tests)}
        for item in tests:
            counts[item["status"]] = counts.get(item["status"], 0) + 1
        exit_code = proc.returncode
        if exit_code == 5:
            status = "no_tests"
            error = "pytest collected no tests for the selected cases."
        elif counts["failed"] or counts["error"] or exit_code not in (0, 5):
            status = "failed"
            error = ""
        else:
            status = "passed"
            error = ""
        return {
            "status": status,
            "error": error,
            "suite": str(suite),
            "filename": suite.name,
            "exit_code": exit_code,
            "duration_ms": elapsed_ms,
            "counts": counts,
            "tests": tests,
            "output_tail": output[-2000:],
        }
