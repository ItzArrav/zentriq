"""Run Lighthouse in a subprocess and normalize the trace into Zentriq metrics."""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import signal
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

from .schemas import LighthouseAudit

METRIC_IDS = {
    "first-contentful-paint": "fcp_ms",
    "largest-contentful-paint": "lcp_ms",
    "total-blocking-time": "tbt_ms",
    "cumulative-layout-shift": "cls",
    "speed-index": "speed_index_ms",
    "interactive": "tti_ms",
    "server-response-time": "ttfb_ms",
    "total-byte-weight": "total_bytes",
    "dom-size": "dom_nodes",
    "max-potential-fid": "max_potential_fid_ms",
}
CATEGORY_LABELS = {
    "performance": "performance",
    "accessibility": "accessibility",
    "best-practices": "security",
    "seo": "seo",
}


async def _chrome_path() -> str:
    env_path = os.environ.get("CHROME_PATH", "").strip()
    if env_path and Path(env_path).exists():
        return env_path
    try:
        from playwright.async_api import async_playwright

        pw = await async_playwright().start()
        try:
            path = pw.chromium.executable_path
        finally:
            await pw.stop()
        if path and Path(path).exists():
            return path
    except Exception:  # noqa: BLE001
        pass
    for candidate in (
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
        "/usr/bin/google-chrome",
        "/usr/bin/google-chrome-stable",
    ):
        if Path(candidate).exists():
            return candidate
    return ""


def _normalize(report: dict) -> LighthouseAudit:
    categories = report.get("categories") or {}
    scores: dict[str, float] = {}
    for key, value in categories.items():
        raw = value.get("score") if isinstance(value, dict) else None
        if raw is not None:
            scores[key] = round(float(raw) * 100, 1)
    audits = report.get("audits") or {}
    metrics: dict[str, float | str | None] = {}
    for audit_id, name in METRIC_IDS.items():
        item = audits.get(audit_id) or {}
        numeric = item.get("numericValue")
        if numeric is not None:
            try:
                metrics[name] = round(float(numeric), 3)
            except (TypeError, ValueError):
                metrics[name] = None
        else:
            metrics[name] = None
    failed: list[dict] = []
    scored = []
    for audit_id, item in audits.items():
        if not isinstance(item, dict):
            continue
        score = item.get("score")
        mode = str(item.get("scoreDisplayMode") or "")
        if score is None or mode in ("notApplicable", "manual", "informative"):
            continue
        if score >= 0.9:
            continue
        scored.append((score, audit_id, item))
    scored.sort(key=lambda row: (row[0], row[1]))
    for score, audit_id, item in scored[:14]:
        failed.append(
            {
                "id": audit_id,
                "title": str(item.get("title") or audit_id)[:160],
                "score": round(float(score), 2),
                "displayValue": str(item.get("displayValue") or "")[:120],
                "description": str(item.get("description") or "")[:300],
            }
        )
    return LighthouseAudit(
        available=True,
        fetched_at=datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC"),
        scores=scores,
        metrics=metrics,
        failed_audits=failed,
    )


async def run_lighthouse(url: str, *, timeout: float = 40.0) -> LighthouseAudit:
    """Run Lighthouse against the page. Returns an unavailable result on runtime errors."""
    binary = shutil.which("lighthouse")
    if not binary:
        return LighthouseAudit(
            available=False,
            error="Lighthouse CLI is not installed in this runtime.",
            fetched_at=datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC"),
        )
    chrome = await _chrome_path()
    with tempfile.TemporaryDirectory(prefix="zentriq-lh-") as tmp:
        out_path = Path(tmp) / "report.json"
        args = [
            binary,
            url,
            "--output=json",
            f"--output-path={out_path}",
            "--only-categories=performance,accessibility,best-practices,seo",
            "--chrome-flags=--headless=new --no-sandbox --disable-dev-shm-usage --disable-gpu",
            "--quiet",
            "--max-wait-for-load=25000",
        ]
        env = os.environ.copy()
        if chrome:
            env["CHROME_PATH"] = chrome
        started = time.perf_counter()
        try:
            proc = await asyncio.create_subprocess_exec(
                *args,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
                env=env,
                start_new_session=True,
            )
            pgid = os.getpgid(proc.pid)
        except Exception as exc:  # noqa: BLE001
            return LighthouseAudit(
                available=False,
                error=f"Could not start Lighthouse: {type(exc).__name__}: {exc}"[:300],
                fetched_at=datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC"),
            )
        try:
            stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=timeout)
            timed_out = False
        except TimeoutError:
            timed_out = True
            # Kill the whole process group: lighthouse spawns its own Chrome,
            # and a dangling Chrome steals memory from the Playwright browser.
            try:
                os.killpg(pgid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                proc.kill()
            stdout, _ = await proc.communicate()
        finally:
            # Clean up any child Chrome left behind (also on nonzero exits).
            try:
                os.killpg(pgid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError, OSError):
                pass
        if timed_out:
            return LighthouseAudit(
                available=False,
                error=f"Lighthouse exceeded {timeout:.0f}s and was stopped.",
                fetched_at=datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC"),
            )
        if proc.returncode != 0 or not out_path.exists():
            tail = (stdout or b"").decode("utf-8", errors="replace")[-500:]
            return LighthouseAudit(
                available=False,
                error=f"Lighthouse exited with code {proc.returncode}: {tail}"[:400],
                fetched_at=datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC"),
            )
        try:
            report = json.loads(out_path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            return LighthouseAudit(
                available=False,
                error=f"Could not parse Lighthouse report: {exc}"[:300],
                fetched_at=datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC"),
            )
        result = _normalize(report)
        result.metrics["duration_ms"] = round((time.perf_counter() - started) * 1000, 0)
        return result
