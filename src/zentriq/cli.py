"""CLI entrypoint: serve, audit, initdb, mcp."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys

from .config import get_settings
from .guardrails import install_log_redaction


async def _audit(args: argparse.Namespace) -> int:
    from .db import ensure_bootstrap, get_session, init_db
    from .models import Run
    from .schemas import CreateRunRequest
    from .service import create_run_record, get_active_api_key_workspace, run_now

    settings = get_settings()
    await init_db()
    await ensure_bootstrap()
    workspace = await get_active_api_key_workspace(settings.zentriq_bootstrap_api_key)
    if workspace is None:
        print("Bootstrap workspace missing. Run `zentriq initdb` first.", file=sys.stderr)
        return 2

    run = await create_run_record(
        workspace,
        CreateRunRequest(
            url=args.url,
            context=args.context,
            role_or_state=args.role,
            max_cases=args.max_cases,
            config={"triggered_by": "cli"},
        ),
    )
    print(f"Zentriq run {run.id} queued for {run.url}")
    await run_now(run.id)

    async with get_session() as session:
        stored = await session.get(Run, run.id)
        await session.refresh(stored)

    run_dir = settings.runs_dir / str(run.id)
    plan = stored.plan or {}
    cases = plan.get("test_cases", [])
    counts = {"PASS": 0, "FAIL": 0, "BLOCKED": 0, "NOT_RUN": 0}
    for case in cases:
        status = case.get("status", "NOT_RUN")
        counts[status] = counts.get(status, 0) + 1

    print(
        json.dumps(
            {
                "run_id": str(run.id),
                "status": stored.status,
                "url": stored.url,
                "elapsed_sec": stored.elapsed_sec,
                "counts": counts,
                "tokens_in": stored.tokens_in,
                "tokens_out": stored.tokens_out,
                "cost_usd": round(stored.cost_usd or 0, 4),
                "report": str(run_dir / "zentriq_report.xlsx"),
                "bundle": str(settings.runs_dir / f"zentriq_{run.id}.zip"),
                "markdown": str(run_dir / "specs" / "test_plan.md"),
                "pytest": str(run_dir / "tests" / "test_zentriq_suite.py"),
            },
            indent=2,
        )
    )
    if stored.status == "FAILED":
        print(f"error: {stored.error}", file=sys.stderr)
        return 1
    if args.fail_on_fail and counts.get("FAIL", 0) > 0:
        return 1
    return 0


def _serve(args: argparse.Namespace) -> int:
    import uvicorn

    uvicorn.run(
        "zentriq.api:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        log_level=args.log_level,
    )
    return 0


async def _initdb() -> int:
    from .db import ensure_bootstrap, init_db

    await init_db()
    key = await ensure_bootstrap()
    print("Database ready (pgvector extension, tables, bootstrap workspace).")
    print(f"Bootstrap API key: {key}")
    return 0


async def _cleanup(args: argparse.Namespace) -> int:
    from .retention import run_retention_cleanup

    result = await run_retention_cleanup(
        artifact_days=args.artifact_days,
        history_days=args.history_days,
    )
    print(json.dumps(result, indent=2))
    return 0


async def _rotate_key() -> int:
    """Point the bootstrap workspace at the key currently in .env."""
    from sqlalchemy import select

    from .db import ensure_bootstrap, get_session, init_db
    from .models import ApiKey
    from .security import hash_api_key, key_prefix

    settings = get_settings()
    raw = settings.zentriq_bootstrap_api_key.strip()
    if not raw:
        print("ZENTRIQ_BOOTSTRAP_API_KEY is empty; set it in .env first.", file=sys.stderr)
        return 2

    await init_db()
    await ensure_bootstrap()
    async with get_session() as session:
        key = await session.scalar(select(ApiKey).order_by(ApiKey.created_at).limit(1))
        if key is None:
            print("No API key row found; run `zentriq initdb` first.", file=sys.stderr)
            return 2
        key.key_hash = hash_api_key(raw)
        key.prefix = key_prefix(raw)
        key.revoked = False
        await session.commit()

    print("Bootstrap key rotated to the value in .env.")
    print(f"API key: {raw}")
    return 0


def main() -> None:
    install_log_redaction()
    parser = argparse.ArgumentParser(prog="zentriq", description="Autonomous AI QA platform")
    sub = parser.add_subparsers(dest="cmd", required=True)

    serve = sub.add_parser("serve", help="Run the API + console UI")
    serve.add_argument("--host", default="0.0.0.0")
    serve.add_argument("--port", type=int, default=8000)
    serve.add_argument("--reload", action="store_true")
    serve.add_argument("--log-level", default="info")

    audit = sub.add_parser("audit", help="Run one audit from the terminal")
    audit.add_argument("url")
    audit.add_argument("--context", default="")
    audit.add_argument("--role", default="guest")
    audit.add_argument("--max-cases", type=int, default=get_settings().zentriq_max_cases)
    audit.add_argument("--fail-on-fail", action="store_true", help="Exit 1 when any case fails (CI gate)")

    cleanup = sub.add_parser("cleanup", help="Delete artifacts/history older than the retention TTL")
    cleanup.add_argument("--artifact-days", type=int, default=None)
    cleanup.add_argument("--history-days", type=int, default=None)

    sub.add_parser("initdb", help="Create schema and bootstrap workspace")
    sub.add_parser("rotate-key", help="Apply ZENTRIQ_BOOTSTRAP_API_KEY from .env to the bootstrap workspace")
    sub.add_parser("mcp", help="Run the MCP stdio server")

    args = parser.parse_args()

    if args.cmd == "serve":
        raise SystemExit(_serve(args))
    if args.cmd == "audit":
        raise SystemExit(asyncio.run(_audit(args)))
    if args.cmd == "initdb":
        raise SystemExit(asyncio.run(_initdb()))
    if args.cmd == "rotate-key":
        raise SystemExit(asyncio.run(_rotate_key()))
    if args.cmd == "cleanup":
        raise SystemExit(asyncio.run(_cleanup(args)))
    if args.cmd == "mcp":
        from .mcp_server import main as mcp_main

        mcp_main()
        return


if __name__ == "__main__":
    main()
