"""Evaluate the PR code reviewer against seeded historical-bug fixtures.

Modes:
  recorded (default, deterministic, no network/LLM spend): a stub client
    returns each case's recorded findings; this exercises ingestion,
    validation, synthesis and the metrics — not model quality.
  live: calls a real provider via the workspace LLM settings for every case;
    costs tokens. Use for nightly/manual measurement, never as a CI gate.

Usage:
  uv run python scripts/eval_code_review.py [--mode recorded|live]
      [--cases evals/code_review_cases.jsonl] [--out evals/results/recorded.json]
      [--min-recall 0.6] [--max-fp-per-pr 3]
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from zentriq.code_review import evaluate_findings, run_code_review, summarize_eval  # noqa: E402
from zentriq.config import get_settings  # noqa: E402
from zentriq.llm import LLMClient, LLMResponse  # noqa: E402

MODEL_OVERRIDE = ""


class RecordedClient(LLMClient):
    """Returns the case's recorded drafts for every stage call.

    Drafts whose category is outside a stage's allowlist are dropped by the
    validator, exactly like a real model emitting cross-category noise.
    """

    def __init__(self, findings: list[dict]) -> None:
        super().__init__(get_settings())
        self._findings = findings

    @property
    def enabled(self) -> bool:  # type: ignore[override]
        return True

    async def chat(self, **kwargs):  # type: ignore[override]
        return LLMResponse(
            content=json.dumps({"findings": self._findings}),
            model="recorded-fixture",
            tokens_in=100,
            tokens_out=200,
            cost_usd=0.0,
            via="recorded",
        )


def _fetcher_for(case: dict) -> object:
    patch_text = (ROOT / case["patch_path"]).read_text(encoding="utf-8")
    files = [
        {
            "filename": case["target_file"],
            "status": "added",
            "patch": patch_text,
            "previous_filename": None,
        }
    ]
    if case.get("has_tests"):
        target = case["target_file"]
        parent = target.rsplit("/", 1)[0] if "/" in target else ""
        stem = target.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        test_path = f"{parent}/test_{stem}.py" if parent else f"test_{stem}.py"
        files.append(
            {
                "filename": test_path,
                "status": "added",
                "patch": "@@ -0,0 +1,2 @@\n+def test_placeholder():\n+    pass\n",
                "previous_filename": None,
            }
        )

    async def _fetch(repo: str, pr_number: int) -> list[dict]:
        return files

    return _fetch


async def _run_case(case: dict, mode: str) -> dict:
    settings = get_settings()
    if mode == "live":
        client = LLMClient(settings)
        if not client.enabled:
            raise SystemExit("live mode needs a configured provider (OPENROUTER_API_KEY)")
    else:
        client = RecordedClient(case.get("recorded_findings") or [])
    llm_cfg = None
    if mode == "live" and MODEL_OVERRIDE:
        llm_cfg = {
            "configured": True,
            "provider": "openrouter",
            "planner_model": MODEL_OVERRIDE,
            "workspace_key": "",
            "base_url": "",
        }
    report = await run_code_review(
        repo=str(case.get("repo") or "eval-fixtures"),
        pr_number=1,
        head_sha=f"eval-{case['case_id']}",
        client=client,
        fetcher=_fetcher_for(case),
        settings=settings,
        overrides=None,
        llm_cfg=llm_cfg,
        source="eval_replay",
    )
    findings = report.get("findings") or []
    metrics = evaluate_findings(case.get("expected_findings") or [], findings)
    meta = report.get("meta") or {}
    return {
        "case_id": case["case_id"],
        "status": report.get("status"),
        **metrics,
        "elapsed_ms": meta.get("elapsed_ms", 0),
        "tokens_in": meta.get("tokens_in", 0),
        "tokens_out": meta.get("tokens_out", 0),
        "cost_usd": meta.get("cost_usd", 0.0),
        "findings": findings,
    }


async def _main_async(args: argparse.Namespace) -> int:
    cases_path = ROOT / args.cases if not Path(args.cases).is_absolute() else Path(args.cases)
    cases = [
        json.loads(line)
        for line in cases_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    results = []
    for case in cases:
        result = await _run_case(case, args.mode)
        results.append(result)
        print(
            f"{result['case_id']:18} status={result['status']:9} "
            f"recall={result['recall']:.2f} precision={result['precision']:.2f} "
            f"fp={result['false_positives']} emitted={result['emitted']} "
            f"latency={result['elapsed_ms']}ms"
        )
    summary = summarize_eval(results)
    out_path = Path(args.out) if args.out else ROOT / "evals" / "results" / f"{args.mode}-results.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps({"mode": args.mode, "summary": summary, "cases": results}, indent=2),
        encoding="utf-8",
    )
    print("\nSUMMARY", json.dumps(summary, indent=2))
    print(f"wrote {out_path}")
    if args.mode == "recorded":
        if args.min_recall is not None and summary["recall"] < args.min_recall:
            print(f"FAIL recall {summary['recall']} < {args.min_recall}")
            return 1
        if args.max_fp_per_pr is not None and summary["false_positives_per_pr"] > args.max_fp_per_pr:
            print(f"FAIL fp/pr {summary['false_positives_per_pr']} > {args.max_fp_per_pr}")
            return 1
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["recorded", "live"], default="recorded")
    parser.add_argument("--cases", default="evals/code_review_cases.jsonl")
    parser.add_argument("--out", default="")
    parser.add_argument("--min-recall", type=float, default=None)
    parser.add_argument("--max-fp-per-pr", type=float, default=None)
    parser.add_argument("--model", default="", help="Live-mode model override, e.g. z-ai/glm-5.3:free")
    args = parser.parse_args()
    global MODEL_OVERRIDE
    MODEL_OVERRIDE = args.model
    raise SystemExit(asyncio.run(_main_async(args)))


if __name__ == "__main__":
    main()
