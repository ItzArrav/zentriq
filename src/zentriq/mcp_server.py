"""MCP server: expose Zentriq audits to IDE agents (Claude Code, Cursor, OpenCode)."""

from __future__ import annotations

import asyncio
import uuid

from mcp.server.mcpserver import MCPServer

from .config import get_settings
from .db import ensure_bootstrap, get_session, init_db
from .models import Run
from .rag import retrieve_memories
from .schemas import CreateRunRequest
from .service import create_run_record, get_active_api_key_workspace, run_now

mcp = MCPServer(
    "zentriq",
    instructions=(
        "Zentriq runs autonomous QA audits on web apps: crawls the DOM, plans P0-P3 test cases, "
        "executes them in Playwright with bounded self-healing, and returns Excel/pytest/CI artifacts."
    ),
)

_ready = False


async def _bootstrap() -> None:
    global _ready
    if _ready:
        return
    await init_db()
    await ensure_bootstrap()
    _ready = True


async def _workspace():
    await _bootstrap()
    settings = get_settings()
    workspace = await get_active_api_key_workspace(settings.zentriq_bootstrap_api_key)
    if workspace is None:
        raise RuntimeError("Bootstrap workspace missing; run `zentriq initdb` first")
    return workspace


@mcp.tool()
async def zentriq_run_audit(
    url: str,
    context: str = "",
    role_or_state: str = "guest",
    max_cases: int = 12,
) -> dict:
    """Run a full QA audit: pruned DOM crawl, risk-based test plan (P0-P3), Playwright
    execution with one-step self-healing, and Excel + pytest + GitHub Actions artifacts."""
    workspace = await _workspace()
    run = await create_run_record(
        workspace,
        CreateRunRequest(url=url, context=context, role_or_state=role_or_state, max_cases=max_cases),
    )
    await asyncio.wait_for(run_now(run.id), timeout=get_settings().zentriq_run_timeout_sec + 60)

    async with get_session() as session:
        stored = await session.get(Run, run.id)
        await session.refresh(stored)
    plan = stored.plan or {}
    cases = plan.get("test_cases", [])
    counts = {"PASS": 0, "FAIL": 0, "BLOCKED": 0, "NOT_RUN": 0}
    for case in cases:
        status = case.get("status", "NOT_RUN")
        counts[status] = counts.get(status, 0) + 1

    run_dir = get_settings().runs_dir / str(run.id)
    return {
        "run_id": str(run.id),
        "status": stored.status,
        "elapsed_sec": stored.elapsed_sec,
        "counts": counts,
        "application_summary": plan.get("application_summary"),
        "risk_areas": plan.get("risk_areas", []),
        "failures": [
            {
                "id": c.get("id"),
                "priority": c.get("priority"),
                "title": c.get("title"),
                "actual": c.get("actual_result"),
                "screenshot": c.get("screenshot_path"),
            }
            for c in cases
            if c.get("status") == "FAIL"
        ][:10],
        "artifacts": {
            "excel_report": str(run_dir / "zentriq_report.xlsx"),
            "markdown_plan": str(run_dir / "specs" / "test_plan.md"),
            "pytest_suite": str(run_dir / "tests" / "test_zentriq_suite.py"),
            "ci_workflow": str(run_dir / ".github" / "workflows" / "zentriq.yml"),
            "json_plan": str(run_dir / "test_plan.json"),
        },
    }


@mcp.tool()
async def zentriq_get_run(run_id: str) -> dict:
    """Fetch a stored audit run by id, including every test case and its status."""
    await _bootstrap()
    try:
        rid = uuid.UUID(run_id)
    except ValueError as exc:
        raise ValueError(f"Invalid run id: {run_id}") from exc
    async with get_session() as session:
        run = await session.get(Run, rid)
        if run is None:
            raise ValueError(f"Run {run_id} not found")
        return {
            "run_id": str(run.id),
            "status": run.status,
            "url": run.url,
            "elapsed_sec": run.elapsed_sec,
            "error": run.error,
            "plan": run.plan,
        }


@mcp.tool()
async def zentriq_search_defects(query: str, top_k: int = 5) -> list[str]:
    """Search Zentriq's RAG memory of past failures, healed locators and testability findings."""
    workspace = await _workspace()
    async with get_session() as session:
        return await retrieve_memories(session, workspace.id, query, top_k=max(1, min(top_k, 20)))


def main() -> None:
    mcp.run("stdio")


if __name__ == "__main__":
    main()
