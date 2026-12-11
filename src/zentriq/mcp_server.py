"""MCP server: expose Zentriq audits to IDE agents (Claude Code, Cursor, OpenCode)."""

from __future__ import annotations

import asyncio
import logging
import uuid

from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings

from .config import get_settings
from .db import ensure_bootstrap, get_session, init_db
from .models import Run
from .rag import retrieve_memories
from .schemas import CreateRunRequest
from .service import create_run_record, get_active_api_key_workspace, run_now, run_queue

log = logging.getLogger("zentriq.mcp")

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


def _header(headers, name: str) -> str:
    for key, value in headers.items():
        if key.lower() == name:
            return value
    return ""


def _http_headers(ctx: Context | None):
    """Return transport headers for HTTP MCP requests, or None on stdio."""
    if ctx is None:
        return None
    # Streamable HTTP attaches the Starlette request (with its headers) to the
    # low-level request context.
    try:
        request = ctx.request_context.request
    except Exception:
        request = None
    headers = getattr(request, "headers", None)
    if not headers:
        try:
            headers = ctx.transport.headers
        except Exception:
            headers = None
    return headers or None


def _raw_key_from_ctx(ctx: Context | None) -> str | None:
    headers = _http_headers(ctx)
    if headers is None:
        return None
    raw = _header(headers, "x-api-key").strip()
    if not raw:
        auth = _header(headers, "authorization").strip()
        if auth.lower().startswith("bearer "):
            raw = auth[7:].strip()
    if not raw:
        raise ToolError("Missing X-API-Key or Authorization: Bearer header")
    return raw


async def _workspace(ctx: Context | None = None):
    raw = _raw_key_from_ctx(ctx)
    if raw is not None:
        workspace = await get_active_api_key_workspace(raw)
        if workspace is None:
            raise ToolError("Invalid or revoked API key")
        return workspace

    # Local stdio transport: use the bootstrap workspace from .env.
    await _bootstrap()
    settings = get_settings()
    workspace = await get_active_api_key_workspace(settings.zentriq_bootstrap_api_key)
    if workspace is None:
        raise RuntimeError("Bootstrap workspace missing; run `zentriq initdb` first")
    return workspace


def _artifact_urls(run_id: uuid.UUID) -> dict[str, str]:
    base = get_settings().public_base_url.rstrip("/")
    return {
        "excel_report": f"{base}/api/v1/runs/{run_id}/artifacts/report",
        "bundle": f"{base}/api/v1/runs/{run_id}/artifacts/bundle",
        "markdown_plan": f"{base}/api/v1/runs/{run_id}/artifacts/markdown",
        "pytest_suite": f"{base}/api/v1/runs/{run_id}/artifacts/pytest",
        "ci_workflow": f"{base}/api/v1/runs/{run_id}/artifacts/workflow",
        "json_plan": f"{base}/api/v1/runs/{run_id}/artifacts/plan_json",
    }


@mcp.tool()
async def zentriq_run_audit(
    ctx: Context,
    url: str,
    context: str = "",
    role_or_state: str = "guest",
    max_cases: int = 12,
) -> dict:
    """Run a full QA audit: pruned DOM crawl, risk-based test plan (P0-P3), Playwright
    execution with one-step self-healing, and Excel + pytest + GitHub Actions artifacts.
    Hosted HTTP transports queue the run and return a run_id to poll with zentriq_get_run."""
    workspace = await _workspace(ctx)
    run = await create_run_record(
        workspace,
        CreateRunRequest(url=url, context=context, role_or_state=role_or_state, max_cases=max_cases),
    )

    if _http_headers(ctx) is not None:
        await run_queue.enqueue(run.id)
        return {
            "run_id": str(run.id),
            "status": "QUEUED",
            "poll_with": "zentriq_get_run",
            "note": "Hosted MCP queues audits. Poll zentriq_get_run(run_id) for status and results.",
            "events_url": f"{get_settings().public_base_url.rstrip('/')}/api/v1/runs/{run.id}/events",
        }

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
        "artifacts": _artifact_urls(run.id),
        "local_artifacts": {
            "run_dir": str(run_dir),
            "excel_report": str(run_dir / "zentriq_report.xlsx"),
            "markdown_plan": str(run_dir / "specs" / "test_plan.md"),
            "pytest_suite": str(run_dir / "tests" / "test_zentriq_suite.py"),
            "ci_workflow": str(run_dir / ".github" / "workflows" / "zentriq.yml"),
            "json_plan": str(run_dir / "test_plan.json"),
        },
    }


@mcp.tool()
async def zentriq_get_run(ctx: Context, run_id: str) -> dict:
    """Fetch a stored audit run by id, including every test case and its status."""
    workspace = await _workspace(ctx)
    try:
        rid = uuid.UUID(run_id)
    except ValueError as exc:
        raise ToolError(f"Invalid run id: {run_id}") from exc
    async with get_session() as session:
        run = await session.get(Run, rid)
        if run is None or run.workspace_id != workspace.id:
            raise ToolError(f"Run {run_id} not found")
        return {
            "run_id": str(run.id),
            "status": run.status,
            "url": run.url,
            "elapsed_sec": run.elapsed_sec,
            "error": run.error,
            "stats": run.stats,
            "plan": run.plan,
            "artifacts": _artifact_urls(run.id),
        }


@mcp.tool()
async def zentriq_search_defects(ctx: Context, query: str, top_k: int = 5) -> list[str]:
    """Search Zentriq's RAG memory of past failures, healed locators and testability findings."""
    workspace = await _workspace(ctx)
    async with get_session() as session:
        return await retrieve_memories(session, workspace.id, query, top_k=max(1, min(top_k, 20)))


def remote_app():
    """ASGI app for hosted Streamable HTTP MCP at /mcp."""
    settings = get_settings()
    public = settings.public_base_url.rstrip("/")
    host = public.split("://", 1)[-1].split("/", 1)[0]
    allowed_hosts = [host, f"{host}:443", "127.0.0.1", "127.0.0.1:8000", "localhost", "localhost:8000"]
    return mcp.streamable_http_app(
        streamable_http_path="/",
        json_response=True,
        stateless_http=True,
        transport_security=TransportSecuritySettings(
            enable_dns_rebinding_protection=True,
            allowed_hosts=allowed_hosts,
            allowed_origins=[public, "http://localhost:8000", "http://127.0.0.1:8000"],
        ),
    )


def main() -> None:
    mcp.run("stdio")


if __name__ == "__main__":
    main()
