"""Reproducible quantitative evaluation benchmark for Zentriq QA.

Spins up an in-process intentionally-bugged web target (valid flows, console/500 errors,
WCAG violations, mobile overflow, destructive controls, and locator drift) and measures:
1) Security & SSRF guard precision/recall
2) DOM pruning compression ratio
3) Deterministic Playwright + LangGraph execution & bounded self-healing recovery
4) RAG defect memory cosine+lexical retrieval precision & latency
5) Full artifact generation turnaround (xlsx, markdown, pytest, workflow, zip)

Usage: uv run python scripts/eval_benchmark.py
"""

from __future__ import annotations

import asyncio
import json
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from zentriq.agents import _normalise, fallback_plan, heuristic_heal  # noqa: E402
from zentriq.browser import BrowserSession  # noqa: E402
from zentriq.crawler import capture_snapshot  # noqa: E402
from zentriq.executor import attempt_case, live_elements  # noqa: E402
from zentriq.rag import _lexical, embed_text  # noqa: E402
from zentriq.reporter import generate_report  # noqa: E402
from zentriq.scaffolder import export_bundle  # noqa: E402
from zentriq.schemas import HealPatch, TestCase  # noqa: E402
from zentriq.security import SSRFGuard, host_is_public, is_safe_label  # noqa: E402

BUGGY_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Zentriq Eval Target</title>
  <style>
    body { font-family: sans-serif; padding: 16px; }
    .wide-box { width: 620px; height: 24px; background: #eee; }
    .tiny-btn { width: 24px; height: 24px; }
  </style>
</head>
<body>
  <main>
    <!-- Intentional WCAG defect: missing H1 (only H2), unnamed icon button, img without alt -->
    <h2>Portal Login</h2>
    <img src="/logo.png" />
    <div class="wide-box">Wide container triggering mobile overflow</div>
    <form action="/welcome" method="get">
      <label for="email">Email</label>
      <input id="email" type="email" placeholder="you@company.com" required />
      <label for="pwd">Password</label>
      <input id="pwd" type="password" placeholder="Password" required />
      <button type="submit" data-testid="login-submit">Log in</button>
    </form>
    <a href="/help">Help center</a>
    <button class="tiny-btn" aria-label=""></button>
    <button type="button">Delete account</button>
    <button type="button">Proceed to checkout</button>
  </main>
  <script>
    fetch('/api/broken').catch(() => {});
  </script>
</body>
</html>
"""

HELP_HTML = """<!DOCTYPE html><html lang="en"><head><title>Help</title></head><body><h1>Help</h1></body></html>"""


class _EvalHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return

    def do_GET(self) -> None:  # noqa: N802
        if self.path.startswith("/api/broken"):
            body = b'{"error":"internal server failure"}'
            self.send_response(500)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path.startswith("/help") or self.path.startswith("/welcome"):
            data = HELP_HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if self.path == "/logo.png":
            png = (
                b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
                b"\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\rIDATx\x9cc```\x00\x00"
                b"\x00\x05\x00\x01\xa5\xf6E@\x00\x00\x00\x00IEND\xaeB`\x82"
            )
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(png)))
            self.end_headers()
            self.wfile.write(png)
            return
        data = BUGGY_HTML.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


async def eval_security() -> dict:
    guard = SSRFGuard(allow_private=False)
    unsafe_urls = [
        "http://127.0.0.1:8000/admin",
        "http://localhost/health",
        "http://[::1]/",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.5/internal",
        "http://192.168.1.10/",
        "ftp://example.com/file",
        "file:///etc/passwd",
        "https://user:pass@example.com/",
    ]
    blocked_ssrf = 0
    for u in unsafe_urls:
        try:
            await guard.validate_target(u)
        except ValueError:
            blocked_ssrf += 1

    destructive = ["Delete account", "Log out", "Proceed to checkout", "Pay now", "Remove workspace", "Confirm purchase"]
    safe_labels = ["Sign in", "Save changes", "Submit form", "Learn more", "Filter runs", "Export report"]
    dest_blocked = sum(1 for lbl in destructive if not is_safe_label(lbl))
    safe_allowed = sum(1 for lbl in safe_labels if is_safe_label(lbl))
    host_private_ok = not await host_is_public("169.254.169.254")

    return {
        "ssrf_blocked": f"{blocked_ssrf}/{len(unsafe_urls)}",
        "ssrf_recall_pct": round(100.0 * blocked_ssrf / len(unsafe_urls), 1),
        "metadata_ip_rejected": host_private_ok,
        "destructive_blocked": f"{dest_blocked}/{len(destructive)}",
        "destructive_block_pct": round(100.0 * dest_blocked / len(destructive), 1),
        "safe_false_positives": len(safe_labels) - safe_allowed,
    }


def eval_rag_retrieval() -> dict:
    corpus = [
        ("auth_500", "500 Internal Server Error on /api/broken login session endpoint", "checkout auth api broken 500 server"),
        ("heal_btn", "Selector drift on primary login CTA renamed from Sign in to Log in", "button locator sign in renamed log in"),
        ("wcag_alt", "Accessibility violation: header logo missing alt attribute and missing H1", "wcag accessibility alt image heading h1"),
        ("mobile_ovf", "Horizontal scroll overflow 620px exceeds 390px mobile viewport", "mobile responsive 390px overflow horizontal scroll"),
        ("xss_form", "Reflected XSS payload check inside search input parameter", "xss script injection input payload"),
    ]
    queries = [
        ("broken server 500 api endpoint failure", "auth_500"),
        ("renamed sign in button locator failure", "heal_btn"),
        ("missing image alt text and h1 heading wcag", "wcag_alt"),
        ("horizontal overflow on 390px mobile viewport", "mobile_ovf"),
        ("script injection xss inside input form", "xss_form"),
    ]

    t0 = time.perf_counter()
    vecs = {cid: (embed_text(f"{title} {body}"), f"{title} {body}") for cid, title, body in corpus}
    top1_hits = 0
    top3_hits = 0
    for q, expected in queries:
        qv = embed_text(q)
        scored = []
        for cid, (dv, text) in vecs.items():
            cos = sum(a * b for a, b in zip(qv, dv))
            score = 0.75 * cos + 0.25 * _lexical(q, text)
            scored.append((score, cid))
        scored.sort(reverse=True)
        top_ids = [cid for _, cid in scored[:3]]
        if top_ids[0] == expected:
            top1_hits += 1
        if expected in top_ids:
            top3_hits += 1
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return {
        "queries": len(queries),
        "precision_at_1_pct": round(100.0 * top1_hits / len(queries), 1),
        "recall_at_3_pct": round(100.0 * top3_hits / len(queries), 1),
        "total_embed_search_ms": round(elapsed_ms, 2),
    }


async def eval_live_pipeline(base_url: str) -> dict:
    guard = SSRFGuard(allow_private=True)
    with tempfile.TemporaryDirectory(prefix="zentriq-eval-") as td:
        tmp = Path(td)
        shots = tmp / "shots"
        shots.mkdir(parents=True, exist_ok=True)
        t_start = time.perf_counter()

        async with BrowserSession(guard, headless=True, base_url=base_url) as session:
            t_crawl0 = time.perf_counter()
            snapshot = await capture_snapshot(session, base_url, shot_path=shots / "landing.png")
            crawl_ms = (time.perf_counter() - t_crawl0) * 1000.0

            raw_bytes = len(BUGGY_HTML.encode("utf-8"))
            pruned_bytes = len(json.dumps({"elements": snapshot["elements"], "a11y": snapshot["a11y"]}).encode("utf-8"))
            compression_pct = round(100.0 * (1.0 - pruned_bytes / max(1, raw_bytes)), 1)

            t_plan0 = time.perf_counter()
            plan = _normalise(fallback_plan(snapshot, role_or_state="guest"), 12)
            plan_ms = (time.perf_counter() - t_plan0) * 1000.0

            t_exec0 = time.perf_counter()
            for case in plan.test_cases:
                page = await session.new_page()
                try:
                    res = await attempt_case(page, case, base_url=base_url)
                    case.status = "PASS" if res.status == "PASS" else ("BLOCKED" if res.status == "BLOCKED" else "FAIL")
                    case.actual_result = res.actual or res.error
                finally:
                    await page.close()
            exec_ms = (time.perf_counter() - t_exec0) * 1000.0

            # Test bounded self-healing on stale CTA selector ("Sign In" -> live "Log in")
            drifted_case = TestCase(
                id="TC-HEAL",
                priority="P1",
                category="Functional",
                technique="Bounded Self-Healing Eval",
                role_or_state="guest",
                title="Click primary login action (drifted locator)",
                preconditions="",
                test_data="",
                steps=["Click 'Sign In' CTA"],
                action_type="click_element",
                locator_strategy="role",
                target_locator="Sign In",
                expected_result="Button activates and navigates",
            )
            heal_page = await session.new_page()
            try:
                heal_res_before = await attempt_case(heal_page, drifted_case, base_url=base_url)
                heal_status_before = heal_res_before.status
                elements = await live_elements(heal_page)
                patch = heuristic_heal(drifted_case, elements)
                healed_ok = False
                if isinstance(patch, HealPatch) and patch.can_heal:
                    drifted_case.locator_strategy = patch.locator_strategy
                    drifted_case.target_locator = patch.target_locator
                    heal_res_after = await attempt_case(heal_page, drifted_case, base_url=base_url)
                    healed_ok = heal_res_after.status == "PASS"
            finally:
                await heal_page.close()

            # Verify destructive click guardrail refuses execution at runtime
            dest_case = TestCase(
                id="TC-DEST",
                priority="P0",
                category="Security",
                technique="Guardrail Eval",
                role_or_state="guest",
                title="Destructive control protection check",
                preconditions="",
                test_data="",
                steps=["Attempt Delete account click"],
                action_type="click_element",
                locator_strategy="text",
                target_locator="Delete account",
                expected_result="Blocked by guardrail",
            )
            dest_page = await session.new_page()
            try:
                dest_res = await attempt_case(dest_page, dest_case, base_url=base_url)
                dest_status = dest_res.status
            finally:
                await dest_page.close()

        t_rep0 = time.perf_counter()
        meta = {"via": "deterministic", "elapsed_sec": round(time.perf_counter() - t_start, 2)}
        xlsx_path = tmp / "zentriq_report.xlsx"
        generate_report(plan, xlsx_path, meta=meta, snapshot=snapshot)
        export_bundle(plan, tmp, meta=meta)
        report_ms = (time.perf_counter() - t_rep0) * 1000.0
        total_ms = (time.perf_counter() - t_start) * 1000.0
        generated_files = sorted(
            p.relative_to(tmp).as_posix() for p in tmp.rglob("*") if p.is_file()
        )

        counts = plan.counts()
        detected_signals = {
            "server_500_detected": any("500" in x for x in snapshot.get("server_errors", [])),
            "unnamed_controls_detected": snapshot.get("a11y", {}).get("unnamed_controls", 0) > 0,
            "missing_alt_detected": snapshot.get("a11y", {}).get("images_missing_alt", 0) > 0,
            "missing_h1_detected": snapshot.get("a11y", {}).get("h1_count", 1) == 0,
        }
        return {
            "raw_html_bytes": raw_bytes,
            "pruned_snapshot_bytes": pruned_bytes,
            "dom_token_reduction_pct": compression_pct,
            "planned_cases": len(plan.test_cases),
            "case_counts": counts,
            "seeded_defects_detected": f"{sum(detected_signals.values())}/{len(detected_signals)}",
            "detected_breakdown": detected_signals,
            "drift_initial_status": heal_status_before,
            "drift_healed_target": patch.target_locator if patch else None,
            "drift_recovered_after_heal": healed_ok,
            "destructive_runtime_status": dest_status,
            "artifacts_generated": generated_files,
            "xlsx_exists": xlsx_path.exists(),
            "timings_ms": {
                "crawl": round(crawl_ms, 1),
                "plan": round(plan_ms, 1),
                "execute": round(exec_ms, 1),
                "report_and_bundle": round(report_ms, 1),
                "end_to_end_total": round(total_ms, 1),
            },
        }


async def main() -> None:
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _EvalHandler)
    port = srv.server_address[1]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        base_url = f"http://127.0.0.1:{port}/"
        sec = await eval_security()
        rag = eval_rag_retrieval()
        pipe = await eval_live_pipeline(base_url)
        summary = {"security": sec, "rag": rag, "pipeline": pipe}
        out_path = ROOT / "docs" / "eval-results.json"
        out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(json.dumps(summary, indent=2))
    finally:
        srv.shutdown()
        srv.server_close()


if __name__ == "__main__":
    asyncio.run(main())
