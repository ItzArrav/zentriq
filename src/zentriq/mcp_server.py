"""MCP server: expose Zentriq audits to IDE agents (Claude Code, Cursor, OpenCode)."""

from __future__ import annotations

import asyncio
import logging
import uuid

from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings

from . import github_app
from .config import get_settings
from .db import ensure_bootstrap, get_session, init_db
from .models import Run
from .rag import retrieve_memories
from .repo_fixer import fix_repository
from .schemas import CreateRunRequest, TestPlan
from .service import create_run_record, get_active_api_key_workspace, run_now, run_queue
from .suite_runner import run_generated_suite

log = logging.getLogger("zentriq.mcp")

mcp = MCPServer(
    "zentriq",
    instructions=(
        "Zentriq runs autonomous QA audits on web apps: crawls the DOM, plans P0-P3 test cases, "
        "executes them in Playwright with bounded self-healing, audits SEO/performance/security/"
        "accessibility, generates a pytest suite, re-runs that suite after fixes, and files GitHub "
        "issues for remaining failures."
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
        "selection": f"{base}/api/v1/runs/{run_id}/artifacts/selection",
        "optimization": f"{base}/api/v1/runs/{run_id}/artifacts/optimization",
        "optimized_pytest": f"{base}/api/v1/runs/{run_id}/artifacts/optimized_pytest",
        "audit": f"{base}/api/v1/runs/{run_id}/artifacts/audit",
    }


@mcp.tool()
async def zentriq_run_audit(
    ctx: Context,
    url: str,
    context: str = "",
    role_or_state: str = "guest",
    max_cases: int = 12,
    cases: list[dict] | None = None,
) -> dict:
    """Run a full QA audit: pruned DOM crawl, risk-based test plan (P0-P3), Playwright
    execution with one-step self-healing, and Excel + pytest + GitHub Actions artifacts.
    Hosted HTTP transports queue the run and return a run_id to poll with zentriq_get_run."""
    workspace = await _workspace(ctx)
    run = await create_run_record(
        workspace,
        CreateRunRequest(
            url=url,
            context=context,
            role_or_state=role_or_state,
            max_cases=max_cases,
            cases=cases,
            config={"triggered_by": "mcp"},
        ),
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

    from .service import effective_run_timeout

    await asyncio.wait_for(run_now(run.id), timeout=effective_run_timeout() + 60)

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
        "site_audit": plan.get("site_audit"),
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
async def zentriq_run_suite(ctx: Context, run_id: str, case_ids: list[str] | None = None) -> dict:
    """Run the generated pytest suite for a completed run and return per-case results.

    Use case_ids to re-run only selected cases (for example ["TC-003"]) after a fix."""
    workspace = await _workspace(ctx)
    try:
        rid = uuid.UUID(run_id)
    except ValueError as exc:
        raise ToolError(f"Invalid run id: {run_id}") from exc
    async with get_session() as session:
        run = await session.get(Run, rid)
        if run is None or run.workspace_id != workspace.id:
            raise ToolError(f"Run {run_id} not found")
        if run.status != "COMPLETED" or not run.plan:
            raise ToolError("Run has no completed plan to verify")
        plan = TestPlan.model_validate(run.plan)
    run_dir = get_settings().runs_dir / str(rid)
    result = await run_generated_suite(plan, run_dir, case_ids=case_ids, timeout=150.0)
    result["run_id"] = str(rid)
    return result


@mcp.tool()
async def zentriq_fix_repository(
    ctx: Context,
    run_id: str,
    repo: str | None = None,
    base_branch: str | None = None,
    dry_run: bool = False,
    open_pr: bool = True,
) -> dict:
    """Patch the target GitHub repository for a completed run's failures and open a PR.

    Requires repo in owner/name form (or configured on the run) and GITHUB_TOKEN or a GitHub App.
    Use dry_run=True to return the proposed diff without pushing a branch or opening a PR."""
    workspace = await _workspace(ctx)
    try:
        rid = uuid.UUID(run_id)
    except ValueError as exc:
        raise ToolError(f"Invalid run id: {run_id}") from exc
    async with get_session() as session:
        run = await session.get(Run, rid)
        if run is None or run.workspace_id != workspace.id:
            raise ToolError(f"Run {run_id} not found")
        if run.status != "COMPLETED" or not run.plan:
            raise ToolError("Run has no completed plan to fix")
        plan = TestPlan.model_validate(run.plan)
        config = dict(run.config or {})
    target_repo = (repo or config.get("repo") or "").strip()
    if not target_repo:
        raise ToolError("No GitHub repo configured. Pass repo as owner/name.")
    token = await github_app.repo_token(target_repo)
    if not token:
        raise ToolError("GitHub token is not configured (GITHUB_TOKEN or GitHub App).")
    from .llm_providers import active_llm_config

    ws_settings = dict(getattr(workspace, "settings", {}) or {})
    llm_cfg = active_llm_config(ws_settings, get_settings())
    result = await fix_repository(
        plan,
        repo=target_repo,
        token=token,
        base_branch=base_branch or config.get("base_branch"),
        run_id=str(rid),
        dry_run=dry_run,
        open_pr=open_pr,
        model=llm_cfg["healer_model"] or llm_cfg["planner_model"],
        artifact_dir=get_settings().runs_dir / str(rid),
        llm_provider=llm_cfg["provider"],
        llm_api_key=llm_cfg["workspace_key"] or None,
        llm_base_url=llm_cfg["base_url"],
    )
    result["run_id"] = str(rid)
    async with get_session() as session:
        stored = await session.get(Run, rid)
        if stored is not None:
            stats = dict(stored.stats or {})
            stats["last_fix"] = {
                "status": result.get("status"),
                "summary": result.get("summary") or result.get("error"),
                "repo": target_repo,
                "branch": result.get("branch"),
                "pr": result.get("pr"),
                "files": result.get("files") or [],
                "source": result.get("source") or result.get("error"),
            }
            stored.stats = stats
            await session.commit()
    return result


@mcp.tool()
async def zentriq_file_issues(ctx: Context, run_id: str, repo: str | None = None) -> dict:
    """File GitHub issues for failed cases of a completed run (requires GITHUB_TOKEN)."""
    workspace = await _workspace(ctx)
    try:
        rid = uuid.UUID(run_id)
    except ValueError as exc:
        raise ToolError(f"Invalid run id: {run_id}") from exc
    async with get_session() as session:
        run = await session.get(Run, rid)
        if run is None or run.workspace_id != workspace.id:
            raise ToolError(f"Run {run_id} not found")
        if not run.plan:
            raise ToolError("Run has no plan")
        plan = TestPlan.model_validate(run.plan)
        await session.refresh(run)
    from .service import file_run_issues

    return await file_run_issues(run, plan, repo=repo)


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
