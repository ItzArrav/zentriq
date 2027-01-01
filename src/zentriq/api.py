"""FastAPI application: multi-tenant audit API, SSE stream and the console UI."""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import logging
import re
import secrets
import smtplib
import time
import uuid
from collections import defaultdict
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import quote, urlparse

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import delete, func, select, update

from . import billing, github_app, github_oauth, google_oauth
from .compare import REDIRECTS, render_compare, render_compare_index
from .config import get_settings
from .db import (
    create_account,
    current_period,
    find_account,
    get_session,
    get_usage,
    init_db,
    provision_workspace,
)
from .db import (
    create_api_key as mint_api_key,
)
from .docs_site import render_core_concepts
from .entitlements import unlimited_emails, workspace_is_unlimited
from .events import bus
from .guardrails import install_log_redaction
from .knowledge import search as knowledge_search
from .llm import LLMClient
from .llm_providers import (
    active_llm_config,
    normalize_base_url,
    provider_catalog,
    provider_id,
    provider_meta,
    remove_provider_key,
    store_provider_config,
    store_provider_key,
    stored_provider_key,
    validate_provider_key,
)
from .mcp_server import mcp as mcp_server
from .mcp_server import remote_app as mcp_remote_app
from .models import (
    ApiKey,
    Application,
    AuditLog,
    DevicePreset,
    InboxMessage,
    IntegrationRequest,
    Invite,
    KnowledgeItem,
    Label,
    PasswordResetToken,
    RagMemory,
    Run,
    Schedule,
    User,
    VerifiedDomain,
    Workspace,
)
from .rag import retrieve_memories
from .ratelimit import rate_limiter, token_fingerprint
from .repo_fixer import fix_repository
from .retention import run_retention_cleanup
from .schemas import (
    AdminKeyIn,
    AdminLoginIn,
    AdminQuotaUpdate,
    AdminUserIn,
    AdminWorkspaceUpdate,
    ApplicationIn,
    AssistantIn,
    CheckoutIn,
    CodeReviewOutcomeIn,
    CreateRunRequest,
    CreateWorkspaceRequest,
    DeviceIn,
    DomainIn,
    FixRequest,
    GoogleExchangeIn,
    IntegrationRequestIn,
    InviteAcceptIn,
    InviteIn,
    KnowledgeIn,
    LabelIn,
    LLMKeyIn,
    LoginRequest,
    MemberIn,
    PasswordResetConfirmIn,
    PasswordResetRequestIn,
    PrWebhookRequest,
    ScheduleIn,
    SettingsIn,
    ShareCreateIn,
    SignupRequest,
    SuiteRunRequest,
    TestDataIn,
    TestPlan,
    WorkspaceRename,
)
from .secret_box import encrypt
from .security import (
    generate_api_key,
    generate_reset_token,
    hash_api_key,
    hash_password,
    hash_reset_token,
    key_prefix,
    require_api_key,
    reset_token_usable,
    verify_github_signature,
    verify_password,
)
from .service import RunConflict, create_run_record, run_queue
from .share import new_share_record, share_is_valid
from .site import render_legal, render_service, render_services_index
from .suite_runner import run_generated_suite

settings = get_settings()
install_log_redaction()
log = logging.getLogger("zentriq.api")


async def require_admin(x_admin_token: str | None = Header(default=None)) -> None:
    expected = settings.zentriq_admin_token
    if not x_admin_token or not hmac.compare_digest(x_admin_token, expected):
        raise HTTPException(status_code=401, detail="Invalid admin token")
UI_DIR = Path(__file__).parent / "ui"


def _page(name: str, *, path: str = "") -> str:
    try:
        html = (UI_DIR / name).read_text(encoding="utf-8")
    except FileNotFoundError:
        return f"<h1>Zentriq page missing: {name}</h1>"
    if "__SITE_URL__" in html:
        base = (get_settings().public_base_url or "http://localhost:8000").rstrip("/")
        html = html.replace("__SITE_URL__", base)
    return html


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await run_queue.start()
    try:
        # Start the Streamable HTTP MCP session manager for the mounted /mcp app.
        async with mcp_server.session_manager.run():
            yield
    finally:
        await run_queue.stop()


OPENAPI_TAGS = [
    {"name": "Auth", "description": "Signup, sign-in, social login and password reset."},
    {"name": "Runs", "description": "Create audits, stream progress and download artifacts."},
    {"name": "Workspaces", "description": "Workspace profile, members, API keys, invites and knowledge."},
    {"name": "Settings", "description": "Planner/healer models, BYO provider keys and workspace settings."},
    {"name": "Setup", "description": "Applications, device presets, network checks and verified domains."},
    {"name": "Memory / RAG", "description": "Search the per-workspace defect memory used for grounding plans."},
    {"name": "Assistant", "description": "Ask Zentriq questions answered from workspace data."},
    {"name": "Automations", "description": "Schedules, labels, test data and inbox tools."},
    {"name": "Integrations", "description": "Connection state for MCP, webhooks, GitHub and CI."},
    {"name": "Admin", "description": "Operator-only workspace, user and retention administration."},
    {"name": "Webhooks", "description": "Inbound pull-request and GitHub webhook triggers."},
]

app = FastAPI(
    title="Zentriq",
    version="0.1.0",
    lifespan=lifespan,
    docs_url=None,  # served by the custom /api/docs route below (fixed Swagger preset)
    redoc_url=None,
    openapi_url="/api/openapi.json",
    openapi_tags=OPENAPI_TAGS,
)


@app.get("/api/docs", include_in_schema=False, response_class=HTMLResponse)
async def swagger_docs() -> str:
    """Swagger UI with the standard apis preset (no standalone layout)."""
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Zentriq API — Swagger UI</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css" />
</head>
<body>
<div id="swagger-ui"></div>
<script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
<script>
window.onload = () => {
  window.ui = SwaggerUIBundle({
    url: "/api/openapi.json",
    dom_id: "#swagger-ui",
    presets: [SwaggerUIBundle.presets.apis]
  });
};
</script>
</body>
</html>"""

_STATIC_DIR = Path(__file__).resolve().parent / "ui" / "static"
if _STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(_STATIC_DIR)), name="static")

# Hosted Streamable HTTP MCP. Clients authenticate with Authorization: Bearer
# or X-API-Key; stdio (`zentriq mcp`) keeps using the bootstrap workspace.
app.mount("/mcp", mcp_remote_app())


@app.middleware("http")
async def _html_no_cache(request, call_next):
    # HTML pages must revalidate so a deploy is never masked by a stale
    # cached console (assets carry their own caching via /static).
    response = await call_next(request)
    media_type = (response.headers.get("content-type") or "").split(";")[0].strip()
    if media_type == "text/html":
        response.headers["Cache-Control"] = "no-cache"
    return response


@app.middleware("http")
async def _mcp_trailing_slash(request, call_next):
    # The mounted MCP app serves its routes from "/", so rewrite the bare
    # endpoint instead of emitting a 307 (which can downgrade to http behind
    # a proxy and breaks clients that do not follow redirects on POST).
    if request.url.path == "/mcp":
        request.scope["path"] = "/mcp/"
    return await call_next(request)


def _client_ip(request: Request) -> str:
    cfg = get_settings()
    if cfg.zentriq_trust_proxy_headers:
        real = (request.headers.get("x-real-ip") or "").strip()
        if real:
            return real[:64]
        forwarded = (request.headers.get("x-forwarded-for") or "").split(",")[0].strip()
        if forwarded:
            return forwarded[:64]
    return (request.client.host if request.client else "unknown")[:64]


def _request_api_key(request: Request) -> str:
    raw = request.headers.get("x-api-key", "").strip()
    if not raw:
        auth = request.headers.get("authorization", "")
        if auth.lower().startswith("bearer "):
            raw = auth[7:].strip()
    return raw


_unlimited_key_cache: dict[str, tuple[float, bool]] = {}


async def _is_unlimited_api_key(raw_key: str) -> bool:
    """Cached check: does this API key belong to an unlimited account?"""
    if not raw_key or not unlimited_emails():
        return False
    fp = token_fingerprint(raw_key)
    now = time.monotonic()
    cached = _unlimited_key_cache.get(fp)
    if cached and now - cached[0] < 60:
        return cached[1]
    result = False
    try:
        async with get_session() as session:
            workspace_id = await session.scalar(
                select(ApiKey.workspace_id).where(
                    ApiKey.key_hash == hash_api_key(raw_key),
                    ApiKey.revoked.is_(False),
                )
            )
            if workspace_id is not None:
                result = await workspace_is_unlimited(session, workspace_id)
    except Exception:  # noqa: BLE001
        result = False
    if len(_unlimited_key_cache) > 2000:
        _unlimited_key_cache.clear()
    _unlimited_key_cache[fp] = (now, result)
    return result


@app.middleware("http")
async def _api_rate_limit(request: Request, call_next):
    path = request.url.path
    is_mcp = path == "/mcp" or path.startswith("/mcp/")
    is_api = path.startswith("/api/v1/")
    if not (is_mcp or is_api):
        return await call_next(request)
    cfg = get_settings()
    if is_mcp:
        scope = "mcp"
        limit = int(cfg.zentriq_rate_limit_mcp_per_minute)
    elif path.rstrip("/") == "/api/v1/runs" and request.method == "POST":
        scope = "runs"
        limit = int(cfg.zentriq_rate_limit_runs_per_minute)
    else:
        scope = "api"
        limit = int(cfg.zentriq_rate_limit_per_minute)
    ip = _client_ip(request)
    raw_key = _request_api_key(request)
    if raw_key and await _is_unlimited_api_key(raw_key):
        return await call_next(request)
    ip_decision = await rate_limiter.check(f"{scope}:ip:{ip}", limit=limit)
    if not ip_decision.allowed:
        return JSONResponse(
            status_code=429,
            content={"detail": "Rate limit exceeded. Slow down and retry shortly.", "scope": scope},
            headers={
                "Retry-After": str(ip_decision.retry_after),
                "X-RateLimit-Limit": str(ip_decision.limit),
                "X-RateLimit-Remaining": "0",
                "X-RateLimit-Reset": str(ip_decision.reset_after),
            },
        )
    token_decision = None
    if raw_key:
        token_decision = await rate_limiter.check(
            f"{scope}:tok:{token_fingerprint(raw_key)}", limit=limit
        )
        if not token_decision.allowed:
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded for this API token.", "scope": scope},
                headers={
                    "Retry-After": str(token_decision.retry_after),
                    "X-RateLimit-Limit": str(token_decision.limit),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(token_decision.reset_after),
                },
            )
    response = await call_next(request)
    decision = token_decision or ip_decision
    response.headers["X-RateLimit-Limit"] = str(decision.limit)
    response.headers["X-RateLimit-Remaining"] = str(decision.remaining)
    response.headers["X-RateLimit-Reset"] = str(decision.reset_after)
    return response


# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def landing() -> str:
    return _page("landing.html")


@app.get("/demo", response_class=HTMLResponse, include_in_schema=False)
async def demo_page() -> str:
    return _page("demo.html")


@app.get("/app", response_class=HTMLResponse, include_in_schema=False)
async def console() -> str:
    return _page("index.html")


@app.get("/docs", response_class=HTMLResponse, include_in_schema=False)
async def docs() -> str:
    return _page("docs.html")


@app.get("/signup", response_class=HTMLResponse, include_in_schema=False)
async def signup_page() -> str:
    return _page("signup.html")


@app.get("/admin", response_class=HTMLResponse, include_in_schema=False)
async def admin_page() -> str:
    return _page("admin.html")


@app.get("/invite", response_class=HTMLResponse, include_in_schema=False)
async def invite_page() -> str:
    return _page("invite.html")


@app.get("/login", response_class=HTMLResponse, include_in_schema=False)
async def login_page() -> str:
    return _page("login.html")


@app.get("/onboarding", response_class=HTMLResponse, include_in_schema=False)
async def onboarding_page() -> str:
    return _page("onboarding.html")


@app.get("/forgot-password", response_class=HTMLResponse, include_in_schema=False)
@app.get("/reset-password", response_class=HTMLResponse, include_in_schema=False)
async def reset_password_page() -> str:
    return _page("reset-password.html")


@app.get("/share/{run_id}", response_class=HTMLResponse, include_in_schema=False)
async def share_page(run_id: str) -> str:
    return _page("public-report.html")


@app.get("/docs/core-concepts/ai-agent-testing", response_class=HTMLResponse, include_in_schema=False)
async def docs_core_concepts() -> str:
    return render_core_concepts()


@app.get("/services", response_class=HTMLResponse, include_in_schema=False)
async def services_index() -> str:
    return render_services_index()


@app.get("/services/{slug}", response_class=HTMLResponse, include_in_schema=False)
async def service_detail(slug: str) -> str:
    html = render_service(slug)
    if html is None:
        raise HTTPException(status_code=404, detail="Service not found")
    return html


@app.get("/compare", response_class=HTMLResponse, include_in_schema=False)
async def compare_index() -> str:
    return render_compare_index()


@app.get("/compare/{slug}", response_class=HTMLResponse, include_in_schema=False)
async def compare_detail(slug: str):
    if slug in REDIRECTS:
        return RedirectResponse(f"/compare/{REDIRECTS[slug]}", status_code=308)
    html = render_compare(slug)
    if html is None:
        raise HTTPException(status_code=404, detail="Comparison not found")
    return html


@app.get("/terms", response_class=HTMLResponse, include_in_schema=False)
async def terms_page() -> str:
    html = render_legal("terms")
    if html is None:
        raise HTTPException(status_code=404, detail="Page not found")
    return html


@app.get("/privacy", response_class=HTMLResponse, include_in_schema=False)
async def privacy_page() -> str:
    html = render_legal("privacy")
    if html is None:
        raise HTTPException(status_code=404, detail="Page not found")
    return html


@app.get("/landing", include_in_schema=False)
async def landing_alias() -> RedirectResponse:
    return RedirectResponse("/", status_code=307)


@app.get("/assets/console.png", include_in_schema=False)
async def console_screenshot() -> FileResponse:
    path = UI_DIR / "console.png"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Screenshot not found")
    return FileResponse(path, media_type="image/png", headers={"Cache-Control": "public, max-age=3600"})


@app.get("/healthz", include_in_schema=False)
async def healthz() -> dict:
    return {"ok": True, "pending": run_queue.pending, "workers": run_queue.workers}


@app.head("/healthz", include_in_schema=False)
async def healthz_head() -> Response:
    """Uptime monitors often probe with HEAD."""
    return Response(status_code=200)


@app.get("/status", response_class=HTMLResponse, include_in_schema=False)
async def status_page() -> str:
    return _page("status.html")


# ---------------------------------------------------------------------------
# Workspaces & auth
# ---------------------------------------------------------------------------


@app.get("/api/v1/me")
async def me(workspace: Workspace = Depends(require_api_key)) -> dict:
    async with get_session() as session:
        usage = await get_usage(session, workspace.id)
        memories = await session.scalar(
            select(func.count(RagMemory.id)).where(RagMemory.workspace_id == workspace.id)
        )
        runs = await session.scalar(select(func.count(Run.id)).where(Run.workspace_id == workspace.id))
        unlimited_audits = await workspace_is_unlimited(session, workspace.id)
        await session.commit()
    llm_cfg = active_llm_config(workspace.settings or {}, settings)
    return {
        "workspace": {"id": str(workspace.id), "name": workspace.name},
        "usage": {
            "period": current_period(),
            "audits_used": usage.audits_used,
            "audits_limit": workspace.monthly_audit_limit,
            "tokens_in": usage.tokens_in,
            "tokens_out": usage.tokens_out,
            "cost_usd": round(usage.cost_usd, 4),
        },
        "rag_memories": memories or 0,
        "runs": runs or 0,
        "llm_enabled": bool(llm_cfg["configured"]),
        "llm_key_source": llm_cfg["key_source"],
        "llm_provider": llm_cfg["provider"],
        "planner_model": llm_cfg["planner_model"],
        "llm_key_updated_at": (workspace.settings or {}).get("llm_key_updated_at"),
        "unlimited_audits": unlimited_audits,
        "concurrency": settings.zentriq_max_concurrency,
    }


@app.get("/api/v1/integrations")
async def list_integrations(workspace: Workspace = Depends(require_api_key)) -> dict:
    """Real connection state for the integrations page (no mock statuses)."""
    async with get_session() as session:
        rows = (
            await session.execute(
                select(IntegrationRequest.name).where(
                    IntegrationRequest.workspace_id == workspace.id
                )
            )
        ).scalars()
        requested = sorted(rows)
        await session.commit()
    return {
        "api": {"connected": True, "detail": "REST API + API key"},
        "mcp": {"connected": True, "detail": "/mcp"},
        "webhooks": {
            "connected": bool(settings.zentriq_webhook_token or settings.zentriq_admin_token),
            "detail": "/api/v1/webhooks/pr",
        },
        "github": {
            "connected": bool(settings.github_token or github_app.configured()),
            "detail": "PR comments + check runs"
            if github_app.configured()
            else "PR comments via GITHUB_TOKEN",
        },
        "github_actions": {"connected": True, "detail": ".github/workflows/zentriq.yml"},
        "requested": requested,
    }


@app.post("/api/v1/integrations/requests", status_code=201)
async def request_integration(
    payload: IntegrationRequestIn, workspace: Workspace = Depends(require_api_key)
) -> dict:
    name = payload.name.strip()
    async with get_session() as session:
        exists = await session.scalar(
            select(IntegrationRequest.id).where(
                IntegrationRequest.workspace_id == workspace.id,
                IntegrationRequest.name == name,
            )
        )
        if exists is None:
            session.add(IntegrationRequest(workspace_id=workspace.id, name=name))
            await session.commit()
        rows = (
            await session.execute(
                select(IntegrationRequest.name).where(
                    IntegrationRequest.workspace_id == workspace.id
                )
            )
        ).scalars()
        requested = sorted(rows)
    return {"requested": requested, "name": name}


@app.post("/api/v1/admin/workspaces/{workspace_id}/quota")
async def admin_set_quota(
    workspace_id: uuid.UUID,
    payload: AdminQuotaUpdate,
    x_admin_token: str | None = Header(default=None),
) -> dict:
    """Owner-only quota top-up (X-Admin-Token). No billing provider required."""
    if not x_admin_token or x_admin_token != settings.zentriq_admin_token:
        raise HTTPException(status_code=401, detail="Invalid admin token")
    async with get_session() as session:
        workspace = await session.get(Workspace, workspace_id)
        if workspace is None:
            raise HTTPException(status_code=404, detail="Workspace not found")
        workspace.monthly_audit_limit = payload.monthly_audit_limit
        usage = await get_usage(session, workspace.id)
        if payload.reset_usage:
            usage.audits_used = 0
        await session.commit()
        return {
            "workspace_id": str(workspace.id),
            "name": workspace.name,
            "monthly_audit_limit": workspace.monthly_audit_limit,
            "audits_used": usage.audits_used,
        }


# ---------------------------------------------------------------------------
# Workspace settings, applications, knowledge, members
# ---------------------------------------------------------------------------

_balance_cache: dict[str, object] = {"value": None, "at": 0.0, "fp": ""}


async def _openrouter_balance(api_key: str | None = None) -> float | None:
    """Remaining OpenRouter credit, so the Models page can explain 402 fallbacks."""
    key = (api_key or settings.openrouter_api_key or "").strip()
    if not key:
        return None
    fp = hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]
    if _balance_cache.get("fp") == fp and time.time() - float(_balance_cache.get("at") or 0) < 120:
        return _balance_cache.get("value")  # type: ignore[return-value]
    try:
        async with httpx.AsyncClient(timeout=4.0) as client:
            resp = await client.get(
                "https://openrouter.ai/api/v1/credits",
                headers={"Authorization": f"Bearer {key}"},
            )
        if resp.status_code != 200:
            return None
        data = resp.json().get("data") or {}
        purchased_remaining = float(data.get("total_credits", 0)) - float(data.get("total_usage", 0))
        # Promo credits arrive as active grant pools (grant_credits/grant_usage),
        # separate from purchased credits; include them when OpenRouter reports them.
        grant_remaining = 0.0
        if data.get("grant_credits") is not None:
            grant_remaining = max(0.0, float(data.get("grant_credits") or 0) - float(data.get("grant_usage") or 0))
        value = round(purchased_remaining + grant_remaining, 4)
        _balance_cache.update({"value": value, "at": time.time(), "fp": fp})
        return value
    except Exception:  # noqa: BLE001
        return None


_verify_cache: dict[str, object] = {"value": None, "at": 0.0, "fp": ""}


async def _openrouter_key_verified(api_key: str | None) -> bool | None:
    """Return whether OpenRouter currently accepts this key (cached per key)."""
    key = (api_key or "").strip()
    if not key:
        return None
    fp = hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]
    if _verify_cache.get("fp") == fp and time.time() - float(_verify_cache.get("at") or 0) < 120:
        cached = _verify_cache.get("value")
        return cached if isinstance(cached, bool) else None
    try:
        async with httpx.AsyncClient(timeout=4.0) as client:
            resp = await client.get(
                "https://openrouter.ai/api/v1/auth/key",
                headers={"Authorization": f"Bearer {key}"},
            )
        if resp.status_code == 200:
            value: bool | None = True
        elif resp.status_code in (401, 403):
            value = False
        else:
            return None
        _verify_cache.update({"value": value, "at": time.time(), "fp": fp})
        return value
    except Exception:  # noqa: BLE001
        return None


MODEL_CATALOG: list[dict] = [
    {"id": "openai/gpt-4o-mini", "label": "GPT-4o mini", "note": "default, cheapest"},
    {"id": "openai/gpt-4.1-mini", "label": "GPT-4.1 mini", "note": "better instructions, needs credit"},
    {"id": "openai/gpt-4o", "label": "GPT-4o", "note": "stronger reasoning, needs credit"},
    {"id": "meta-llama/llama-3.3-70b-instruct", "label": "Llama 3.3 70B", "note": "open weights, needs credit"},
    {"id": "mistralai/mistral-small-3.2-24b-instruct", "label": "Mistral Small 3.2", "note": "fast, needs credit"},
]


def _app_dict(app: Application) -> dict:
    return {
        "id": str(app.id),
        "name": app.name,
        "url": app.url,
        "environment": app.environment,
        "is_default": app.is_default,
        "created_at": app.created_at.isoformat() if app.created_at else "",
    }


@app.get("/api/v1/settings")
async def read_settings(workspace: Workspace = Depends(require_api_key)) -> dict:
    current = dict(workspace.settings or {})
    llm_cfg = active_llm_config(current, settings)
    meta = provider_meta(llm_cfg["provider"])
    return {
        "planner_model": llm_cfg["planner_model"],
        "healer_model": llm_cfg["healer_model"],
        "allowed_domains": current.get("allowed_domains") or [],
        "webhook_url": current.get("webhook_url") or "",
        "skip_paths": current.get("skip_paths") or [],
        "comment_mode": current.get("comment_mode") or "summary",
        "llm_provider": llm_cfg["provider"],
        "llm_key": {
            "provider": llm_cfg["provider"],
            "source": llm_cfg["key_source"],
            "hint": llm_cfg["key_hint"],
            "server_key": llm_cfg["server_key"],
            "requires_key": llm_cfg["requires_key"],
            "configured": llm_cfg["configured"],
            "key_url": meta.get("key_url") or "",
        },
        "llm_hints": {
            pid: hint
            for pid in [p["id"] for p in provider_catalog()]
            if (hint := stored_provider_key(current, pid)[1])
        },
        "llm_base_urls": current.get("llm_base_urls") or {},
        "llm_models": current.get("llm_models") or {},
        "providers": provider_catalog(),
        "defaults": {
            "planner_model": llm_cfg["planner_model"],
            "healer_model": llm_cfg["healer_model"],
        },
        "models": MODEL_CATALOG,
    }


@app.post("/api/v1/settings/llm")
@app.post("/api/v1/settings/llm-key")
async def save_llm_key(
    payload: LLMKeyIn, workspace: Workspace = Depends(require_api_key)
) -> dict:
    """Save provider + optional key + models. Any supported API, any model id.

    Keys are validated live when reachable, stored encrypted and never returned -
    only a masked hint.
    """
    current = dict(workspace.settings or {})
    provider = provider_id(payload.provider or current.get("llm_provider") or "openrouter")
    meta = provider_meta(provider)
    raw_key = (payload.api_key or "").strip()
    if provider == "openrouter" and raw_key and not raw_key.startswith("sk-or-"):
        raise HTTPException(status_code=400, detail="This does not look like an OpenRouter key (they start with sk-or-).")

    # Resolve + validate the base URL for custom/local providers (SSRF-guarded).
    custom_base = bool(meta.get("custom_base"))
    final_base = str(meta.get("base_url") or "")
    if custom_base:
        existing_urls = current.get("llm_base_urls") if isinstance(current.get("llm_base_urls"), dict) else {}
        if payload.base_url is not None and payload.base_url.strip():
            candidate_base = payload.base_url.strip()
        elif payload.base_url is not None and not payload.base_url.strip():
            candidate_base = ""
        else:
            candidate_base = str(existing_urls.get(provider) or current.get("llm_base_url") or meta.get("base_url") or "")
        try:
            final_base = await normalize_base_url(provider, candidate_base)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    existing_key, _existing_hint = stored_provider_key(current, provider)
    validation = {"verified": False, "label": "", "error": ""}
    upstream_note = ""
    if raw_key:
        validation = await validate_provider_key(provider, raw_key, final_base)
        if validation.get("error"):
            raise HTTPException(status_code=400, detail=str(validation["error"]))
        upstream_note = str(validation.get("label") or "")
    else:
        server_fallback = provider == "openrouter" and settings.llm_enabled
        if meta.get("requires_key") and not existing_key and not server_fallback:
            raise HTTPException(status_code=400, detail=f"{meta['label']} needs an API key.")
        if provider == "ollama" and not raw_key and not existing_key and not settings.zentriq_allow_private_targets:
            raise HTTPException(
                status_code=400,
                detail="Local Ollama is blocked by SSRF protection on this deployment (private targets are disabled).",
            )

    async with get_session() as session:
        ws = await session.get(Workspace, workspace.id)
        if ws is None:
            raise HTTPException(status_code=404, detail="Workspace not found")
        stored = dict(ws.settings or {})
        if raw_key:
            stored = store_provider_key(stored, provider, raw_key)
            stored["llm_key_updated_at"] = time.time()
        stored = store_provider_config(
            stored,
            provider,
            base_url=(final_base if custom_base else None),
            planner_model=payload.planner_model,
            healer_model=payload.healer_model,
        )
        ws.settings = stored
        await session.commit()
        saved_cfg = active_llm_config(stored, settings)
    if raw_key:
        verified = bool(validation.get("verified"))
        if verified:
            note = f"Verified with {meta['label']}" + (f" — {upstream_note}" if upstream_note else "") + "."
        else:
            note = f"Saved; {meta['label']} could not be reached to verify the key just now."
    else:
        verified = False
        if saved_cfg["key_source"] == "workspace":
            note = f"Using the saved {meta['label']} key ({saved_cfg['key_hint']})."
        elif saved_cfg["key_source"] == "server" and provider == "openrouter":
            note = "Using the deployment OpenRouter key. Add your own key to take control of model spend."
        elif provider in ("ollama", "custom"):
            note = "Using this endpoint without a key."
        else:
            note = f"{meta['label']} is configured."
    return {
        "saved": True,
        "provider": provider,
        "hint": saved_cfg["key_hint"],
        "source": saved_cfg["key_source"],
        "verified": verified,
        "label": upstream_note,
        "note": note,
        "configured": bool(saved_cfg["configured"]),
        "planner_model": saved_cfg["planner_model"],
        "healer_model": saved_cfg["healer_model"],
        "base_url": final_base if custom_base else "",
    }


@app.delete("/api/v1/settings/llm")
@app.delete("/api/v1/settings/llm-key")
async def clear_llm_key(
    provider: str | None = None, workspace: Workspace = Depends(require_api_key)
) -> dict:
    current = dict(workspace.settings or {})
    target = provider_id(provider or current.get("llm_provider") or "openrouter")
    async with get_session() as session:
        ws = await session.get(Workspace, workspace.id)
        if ws is None:
            raise HTTPException(status_code=404, detail="Workspace not found")
        stored = remove_provider_key(dict(ws.settings or {}), target)
        ws.settings = stored
        await session.commit()
        cfg = active_llm_config(stored, settings)
    if cfg["configured"]:
        note = f"{provider_meta(target)['label']} key removed. Runs will use the deployment key." if target == "openrouter" and settings.llm_enabled else f"{provider_meta(target)['label']} key removed."
    else:
        note = f"{provider_meta(target)['label']} key removed. No LLM key remains; the deterministic planner will be used."
    return {
        "saved": False,
        "provider": target,
        "source": cfg["key_source"],
        "configured": bool(cfg["configured"]),
        "note": note,
    }


@app.get("/api/v1/settings/balance")
async def openrouter_balance(workspace: Workspace = Depends(require_api_key)) -> dict:
    cfg = active_llm_config(workspace.settings or {}, settings)
    if cfg["provider"] != "openrouter":
        return {"balance_usd": None, "source": "none", "credential_verified": None}
    return {
        "balance_usd": await _openrouter_balance(cfg["workspace_key"] or None),
        "source": cfg["key_source"],
        "credential_verified": await _openrouter_key_verified(cfg["api_key"] or None),
        "key_hint": cfg["key_hint"],
        "key_updated_at": (workspace.settings or {}).get("llm_key_updated_at"),
    }


@app.patch("/api/v1/settings")
async def update_settings(
    payload: SettingsIn, workspace: Workspace = Depends(require_api_key)
) -> dict:
    async with get_session() as session:
        ws = await session.get(Workspace, workspace.id)
        if ws is None:
            raise HTTPException(status_code=404, detail="Workspace not found")
        current = dict(ws.settings or {})
        active_provider = provider_id(current.get("llm_provider"))
        if payload.planner_model is not None:
            planner_val = payload.planner_model.strip()[:160] or None
            current["planner_model"] = planner_val
            if planner_val:
                models_map = dict(current.get("llm_models") or {}) if isinstance(current.get("llm_models"), dict) else {}
                entry = dict(models_map.get(active_provider) or {})
                entry["planner"] = planner_val
                models_map[active_provider] = entry
                current["llm_models"] = models_map
        if payload.healer_model is not None:
            healer_val = payload.healer_model.strip()[:160] or None
            current["healer_model"] = healer_val
            if healer_val:
                models_map = dict(current.get("llm_models") or {}) if isinstance(current.get("llm_models"), dict) else {}
                entry = dict(models_map.get(active_provider) or {})
                entry["healer"] = healer_val
                models_map[active_provider] = entry
                current["llm_models"] = models_map
        if payload.webhook_url is not None:
            hook = payload.webhook_url.strip()
            if hook and not hook.startswith(("http://", "https://")):
                raise HTTPException(status_code=422, detail="Webhook URL must be http(s)")
            current["webhook_url"] = hook[:2048]
        if payload.skip_paths is not None:
            current["skip_paths"] = [
                path.strip()[:200] for path in payload.skip_paths[:50] if path.strip()
            ]
        if payload.comment_mode is not None:
            current["comment_mode"] = payload.comment_mode
        if payload.load_requests is not None:
            current["load_requests"] = payload.load_requests
        if payload.load_concurrency is not None:
            current["load_concurrency"] = payload.load_concurrency
        if payload.allowed_domains is not None:
            cleaned: list[str] = []
            for raw in payload.allowed_domains[:50]:
                host = raw.strip().lower()
                if "://" in host:
                    host = (urlparse(host).hostname or "").lower()
                host = host.lstrip(".").split("/")[0]
                if host and host not in cleaned:
                    cleaned.append(host[:253])
            current["allowed_domains"] = cleaned
        ws.settings = current
        await session.commit()
        await session.refresh(ws)
        result = dict(ws.settings or {})
    return {
        "planner_model": result.get("planner_model") or settings.zentriq_planner_model,
        "healer_model": result.get("healer_model") or settings.zentriq_healer_model,
        "allowed_domains": result.get("allowed_domains") or [],
        "webhook_url": result.get("webhook_url") or "",
        "skip_paths": result.get("skip_paths") or [],
        "comment_mode": result.get("comment_mode") or "summary",
    }


@app.get("/api/v1/applications")
async def list_applications(workspace: Workspace = Depends(require_api_key)) -> dict:
    async with get_session() as session:
        rows = (
            await session.execute(
                select(Application)
                .where(Application.workspace_id == workspace.id)
                .order_by(Application.created_at)
            )
        ).scalars().all()
        apps = [_app_dict(a) for a in rows]
        await session.commit()
    return {"applications": apps}


@app.post("/api/v1/applications", status_code=201)
async def create_application(
    payload: ApplicationIn, workspace: Workspace = Depends(require_api_key)
) -> dict:
    parsed = urlparse(payload.url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise HTTPException(status_code=422, detail="Application URL must be http(s) with a hostname")
    async with get_session() as session:
        if payload.is_default:
            await session.execute(
                update(Application)
                .where(Application.workspace_id == workspace.id)
                .values(is_default=False)
            )
        app = Application(
            workspace_id=workspace.id,
            name=payload.name.strip(),
            url=payload.url.strip(),
            environment=payload.environment,
            is_default=payload.is_default,
        )
        session.add(app)
        await session.commit()
        await session.refresh(app)
        data = _app_dict(app)
    return data


@app.delete("/api/v1/applications/{app_id}", status_code=204)
async def delete_application(app_id: uuid.UUID, workspace: Workspace = Depends(require_api_key)) -> None:
    async with get_session() as session:
        app = await session.get(Application, app_id)
        if app is None or app.workspace_id != workspace.id:
            raise HTTPException(status_code=404, detail="Application not found")
        await session.delete(app)
        await session.commit()


@app.get("/api/v1/knowledge")
async def list_knowledge(workspace: Workspace = Depends(require_api_key)) -> dict:
    async with get_session() as session:
        rows = (
            await session.execute(
                select(KnowledgeItem)
                .where(KnowledgeItem.workspace_id == workspace.id)
                .order_by(KnowledgeItem.created_at)
            )
        ).scalars().all()
        items = [
            {
                "id": str(k.id),
                "kind": k.kind,
                "title": k.title,
                "body": k.body,
                "created_at": k.created_at.isoformat() if k.created_at else "",
            }
            for k in rows
        ]
        await session.commit()
    return {"items": items}


@app.post("/api/v1/knowledge", status_code=201)
async def create_knowledge(
    payload: KnowledgeIn, workspace: Workspace = Depends(require_api_key)
) -> dict:
    async with get_session() as session:
        item = KnowledgeItem(
            workspace_id=workspace.id,
            kind=payload.kind,
            title=payload.title.strip(),
            body=payload.body.strip(),
        )
        session.add(item)
        await session.commit()
        await session.refresh(item)
        data = {
            "id": str(item.id),
            "kind": item.kind,
            "title": item.title,
            "body": item.body,
            "created_at": item.created_at.isoformat() if item.created_at else "",
        }
    return data


@app.delete("/api/v1/knowledge/{item_id}", status_code=204)
async def delete_knowledge(item_id: uuid.UUID, workspace: Workspace = Depends(require_api_key)) -> None:
    async with get_session() as session:
        item = await session.get(KnowledgeItem, item_id)
        if item is None or item.workspace_id != workspace.id:
            raise HTTPException(status_code=404, detail="Knowledge item not found")
        await session.delete(item)
        await session.commit()


@app.get("/api/v1/members")
async def list_members(workspace: Workspace = Depends(require_api_key)) -> dict:
    async with get_session() as session:
        rows = (
            await session.execute(
                select(User).where(User.workspace_id == workspace.id).order_by(User.id)
            )
        ).scalars().all()
        members = [
            {
                "id": str(u.id),
                "email": u.email,
                "role": u.role,
                "has_password": bool(u.password_hash),
                "created_at": u.created_at.isoformat() if u.created_at else "",
            }
            for u in rows
        ]
        await session.commit()
    return {"members": members}


@app.post("/api/v1/members", status_code=201)
async def add_member(payload: MemberIn, workspace: Workspace = Depends(require_api_key)) -> dict:
    email = payload.email.strip().lower()
    if await find_account(email) is not None:
        raise HTTPException(status_code=409, detail="That email already has an account")
    async with get_session() as session:
        user = User(
            workspace_id=workspace.id,
            email=email,
            role=payload.role,
            password_hash=hash_password(payload.password),
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        data = {
            "id": str(user.id),
            "email": user.email,
            "role": user.role,
            "has_password": True,
            "created_at": user.created_at.isoformat() if user.created_at else "",
        }
    return data


@app.get("/api/v1/api-keys")
async def list_api_keys(workspace: Workspace = Depends(require_api_key)) -> dict:
    async with get_session() as session:
        rows = (
            await session.execute(
                select(ApiKey)
                .where(ApiKey.workspace_id == workspace.id)
                .order_by(ApiKey.created_at.desc())
            )
        ).scalars().all()
        keys = [
            {
                "id": str(k.id),
                "name": k.name,
                "prefix": k.prefix,
                "revoked": k.revoked,
                "created_at": k.created_at.isoformat() if k.created_at else "",
                "last_used_at": k.last_used_at.isoformat() if k.last_used_at else None,
            }
            for k in rows
        ]
        await session.commit()
    return {"keys": keys}


@app.delete("/api/v1/api-keys/{key_id}", status_code=204)
async def revoke_api_key(key_id: uuid.UUID, workspace: Workspace = Depends(require_api_key)) -> None:
    async with get_session() as session:
        key = await session.get(ApiKey, key_id)
        if key is None or key.workspace_id != workspace.id:
            raise HTTPException(status_code=404, detail="API key not found")
        key.revoked = True
        await session.commit()


@app.delete("/api/v1/knowledge-graph")
async def reset_knowledge_graph(workspace: Workspace = Depends(require_api_key)) -> dict:
    async with get_session() as session:
        result = await session.execute(
            delete(RagMemory).where(RagMemory.workspace_id == workspace.id)
        )
        await session.commit()
    return {"deleted": result.rowcount or 0}


ASSISTANT_SCHEMA = {
    "type": "object",
    "properties": {"answer": {"type": "string"}},
    "required": ["answer"],
    "additionalProperties": False,
}


@app.post("/api/v1/assistant")
async def ask_assistant(
    payload: AssistantIn, workspace: Workspace = Depends(require_api_key)
) -> dict:
    """Answer questions from this workspace's recent runs; deterministic fallback included."""
    async with get_session() as session:
        runs = (
            await session.execute(
                select(Run)
                .where(Run.workspace_id == workspace.id)
                .order_by(Run.created_at.desc())
                .limit(6)
            )
        ).scalars().all()
        latest = next((r for r in runs if r.status == "COMPLETED" and r.plan), None)
        usage = await get_usage(session, workspace.id)
        await session.commit()

    lines = [
        f"Workspace: {workspace.name} ({workspace.plan}), audits {usage.audits_used}/{workspace.monthly_audit_limit}.",
    ]
    for run in runs:
        counts = (run.stats or {}).get("counts") or {}
        bits = " ".join(f"{k}={v}" for k, v in counts.items() if k != "TOTAL")
        lines.append(
            f"- {run.created_at:%Y-%m-%d %H:%M} {run.product} {run.status} {run.url} "
            f"cases={counts.get('TOTAL', 0)} {bits}".strip()
        )
    fallback = "No completed audits yet. Run an audit and I can summarise failures and coverage."
    if latest:
        cases = (latest.plan or {}).get("test_cases", [])
        fails = [c for c in cases if c.get("status") == "FAIL"][:5]
        counts = (latest.stats or {}).get("counts") or {}
        fallback = (
            f"Latest completed audit: {latest.url} — {counts.get('TOTAL', 0)} cases, "
            f"{counts.get('PASS', 0)} passed, {counts.get('FAIL', 0)} failed, "
            f"{counts.get('BLOCKED', 0)} blocked."
        )
        if fails:
            fallback += " Failures: " + "; ".join(
                f"{c.get('id')} {c.get('title', '')[:80]}" for c in fails
            )
        lines.append("Latest plan cases:")
        for case in cases[:20]:
            lines.append(
                f"- {case.get('id')} {case.get('priority')} {case.get('status')} "
                f"{case.get('title', '')[:100]} | {str(case.get('actual_result', ''))[:160]}"
            )

    question = payload.question.strip()
    hits = knowledge_search(question, 6)
    guide = "\n\n".join(f"[{hit['title']}]\n{hit['text']}" for hit in hits)
    if not guide:
        guide = "No matching product-guide section."
    if not latest and hits:
        fallback = hits[0]["text"][:700]
    answer = fallback
    model_used = None
    try:
        llm_cfg = active_llm_config(workspace.settings or {}, settings)
        client = LLMClient(
            settings,
            api_key=llm_cfg["workspace_key"] or None,
            provider=llm_cfg["provider"],
            base_url=llm_cfg["base_url"],
        )
        resp = await client.chat(
            system=(
                "You are Zentriq's product and QA assistant. Answer from PRODUCT KNOWLEDGE first, then "
                "WORKSPACE CONTEXT. When asked what Zentriq can do, list the relevant modes, pages, "
                "settings and options explicitly. When asked why Zentriq over alternatives, compare "
                "against scripted suites, manual QA and hosted AI QA. Be concise (max 160 words), use "
                "concrete option names, and say when the guide does not cover something."
            ),
            user=(
                f"PRODUCT KNOWLEDGE:\n{guide}\n\nWORKSPACE CONTEXT:\n"
                + "\n".join(lines)
                + f"\n\nQuestion: {question}"
            ),
            model=llm_cfg["planner_model"],
            schema=ASSISTANT_SCHEMA,
            schema_name="zentriq_answer",
            temperature=0.2,
            max_tokens=900,
        )
        import json as _json

        parsed = _json.loads(resp.content)
        if parsed.get("answer"):
            answer = str(parsed["answer"]).strip()
            model_used = resp.model
    except Exception:  # noqa: BLE001 - fallback must always answer
        pass
    return {"answer": answer, "model": model_used, "runs": len(runs)}


@app.get("/api/v1/devices")
async def list_devices(workspace: Workspace = Depends(require_api_key)) -> dict:
    async with get_session() as session:
        rows = (
            await session.execute(
                select(DevicePreset)
                .where(DevicePreset.workspace_id == workspace.id)
                .order_by(DevicePreset.created_at)
            )
        ).scalars().all()
        devices = [
            {
                "id": str(d.id),
                "name": d.name,
                "width": d.width,
                "height": d.height,
                "user_agent": d.user_agent,
                "is_default": d.is_default,
            }
            for d in rows
        ]
        await session.commit()
    return {"devices": devices}


@app.post("/api/v1/devices", status_code=201)
async def create_device(payload: DeviceIn, workspace: Workspace = Depends(require_api_key)) -> dict:
    async with get_session() as session:
        if payload.is_default:
            await session.execute(
                update(DevicePreset)
                .where(DevicePreset.workspace_id == workspace.id)
                .values(is_default=False)
            )
        device = DevicePreset(
            workspace_id=workspace.id,
            name=payload.name.strip(),
            width=payload.width,
            height=payload.height,
            user_agent=payload.user_agent.strip(),
            is_default=payload.is_default,
        )
        session.add(device)
        await session.commit()
        await session.refresh(device)
        data = {
            "id": str(device.id),
            "name": device.name,
            "width": device.width,
            "height": device.height,
            "user_agent": device.user_agent,
            "is_default": device.is_default,
        }
    return data


@app.delete("/api/v1/devices/{device_id}", status_code=204)
async def delete_device(device_id: uuid.UUID, workspace: Workspace = Depends(require_api_key)) -> None:
    async with get_session() as session:
        device = await session.get(DevicePreset, device_id)
        if device is None or device.workspace_id != workspace.id:
            raise HTTPException(status_code=404, detail="Device preset not found")
        await session.delete(device)
        await session.commit()


_egress_cache: dict[str, object] = {"ip": None, "at": 0.0}


async def _egress_ip() -> str | None:
    import time as _time

    if _time.time() - float(_egress_cache["at"]) < 300 and _egress_cache["ip"]:
        return str(_egress_cache["ip"])
    for url in ("https://api.ipify.org?format=json", "https://ifconfig.me/ip", "https://icanhazip.com"):
        try:
            async with httpx.AsyncClient(timeout=7.0) as client:
                resp = await client.get(url)
            if resp.status_code != 200:
                continue
            text = resp.text.strip()
            ip = resp.json().get("ip") if text.startswith("{") else text
            if ip:
                _egress_cache.update({"ip": ip, "at": _time.time()})
                return str(ip)
        except Exception:  # noqa: BLE001
            continue
    return None


@app.get("/api/v1/network")
async def network_info(workspace: Workspace = Depends(require_api_key)) -> dict:
    current = dict(workspace.settings or {})
    return {
        "egress_ip": await _egress_ip(),
        "allowed_domains": current.get("allowed_domains") or [],
        "note": "Audits originate from this address. Add it to private-network allowlists.",
    }


@app.get("/api/v1/schedules")
async def list_schedules(workspace: Workspace = Depends(require_api_key)) -> dict:
    async with get_session() as session:
        rows = (
            await session.execute(
                select(Schedule)
                .where(Schedule.workspace_id == workspace.id)
                .order_by(Schedule.created_at)
            )
        ).scalars().all()
        items = [
            {
                "id": str(s.id),
                "name": s.name,
                "url": s.url,
                "product": s.product,
                "interval_minutes": s.interval_minutes,
                "enabled": s.enabled,
                "next_run_at": s.next_run_at.isoformat() if s.next_run_at else None,
                "last_run_at": s.last_run_at.isoformat() if s.last_run_at else None,
                "last_run_id": str(s.last_run_id) if s.last_run_id else None,
            }
            for s in rows
        ]
        await session.commit()
    return {"schedules": items}


@app.post("/api/v1/schedules", status_code=201)
async def create_schedule(
    payload: ScheduleIn, workspace: Workspace = Depends(require_api_key)
) -> dict:
    from datetime import UTC, datetime, timedelta

    parsed = urlparse(payload.url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise HTTPException(status_code=422, detail="Schedule URL must be http(s)")
    now = datetime.now(UTC)
    async with get_session() as session:
        row = Schedule(
            workspace_id=workspace.id,
            name=payload.name.strip() or "Scheduled audit",
            url=payload.url.strip(),
            product=payload.product,
            config=payload.config or {},
            interval_minutes=payload.interval_minutes,
            enabled=True,
            next_run_at=now + timedelta(minutes=payload.interval_minutes),
        )
        session.add(row)
        await session.commit()
        await session.refresh(row)
        data = {
            "id": str(row.id),
            "name": row.name,
            "url": row.url,
            "product": row.product,
            "interval_minutes": row.interval_minutes,
            "enabled": row.enabled,
            "next_run_at": row.next_run_at.isoformat() if row.next_run_at else None,
            "last_run_at": None,
            "last_run_id": None,
        }
    return data


@app.patch("/api/v1/schedules/{schedule_id}")
async def toggle_schedule(
    schedule_id: uuid.UUID, workspace: Workspace = Depends(require_api_key)
) -> dict:
    async with get_session() as session:
        row = await session.get(Schedule, schedule_id)
        if row is None or row.workspace_id != workspace.id:
            raise HTTPException(status_code=404, detail="Schedule not found")
        row.enabled = not row.enabled
        enabled = row.enabled
        await session.commit()
    return {"id": str(schedule_id), "enabled": enabled}


@app.delete("/api/v1/schedules/{schedule_id}", status_code=204)
async def delete_schedule(
    schedule_id: uuid.UUID, workspace: Workspace = Depends(require_api_key)
) -> None:
    async with get_session() as session:
        row = await session.get(Schedule, schedule_id)
        if row is None or row.workspace_id != workspace.id:
            raise HTTPException(status_code=404, detail="Schedule not found")
        await session.delete(row)
        await session.commit()


@app.get("/api/v1/labels")
async def list_labels(workspace: Workspace = Depends(require_api_key)) -> dict:
    async with get_session() as session:
        rows = (
            await session.execute(
                select(Label).where(Label.workspace_id == workspace.id).order_by(Label.name)
            )
        ).scalars().all()
        items = [{"id": str(label.id), "name": label.name} for label in rows]
        await session.commit()
    return {"labels": items}


@app.post("/api/v1/labels", status_code=201)
async def create_label(payload: LabelIn, workspace: Workspace = Depends(require_api_key)) -> dict:
    async with get_session() as session:
        exists = await session.scalar(
            select(Label.id).where(
                Label.workspace_id == workspace.id, Label.name == payload.name.strip()
            )
        )
        if exists:
            raise HTTPException(status_code=409, detail="Label already exists")
        row = Label(workspace_id=workspace.id, name=payload.name.strip())
        session.add(row)
        await session.commit()
        await session.refresh(row)
        data = {"id": str(row.id), "name": row.name}
    return data


@app.delete("/api/v1/labels/{label_id}", status_code=204)
async def delete_label(label_id: uuid.UUID, workspace: Workspace = Depends(require_api_key)) -> None:
    async with get_session() as session:
        row = await session.get(Label, label_id)
        if row is None or row.workspace_id != workspace.id:
            raise HTTPException(status_code=404, detail="Label not found")
        await session.delete(row)
        await session.commit()


@app.get("/api/v1/invites")
async def list_invites(workspace: Workspace = Depends(require_api_key)) -> dict:
    async with get_session() as session:
        rows = (
            await session.execute(
                select(Invite).where(Invite.workspace_id == workspace.id).order_by(Invite.created_at.desc())
            )
        ).scalars().all()
        items = [
            {
                "id": str(i.id),
                "email": i.email,
                "role": i.role,
                "expires_at": i.expires_at.isoformat() if i.expires_at else None,
                "used_at": i.used_at.isoformat() if i.used_at else None,
            }
            for i in rows
        ]
        await session.commit()
    return {"invites": items}


@app.post("/api/v1/invites", status_code=201)
async def create_invite(payload: InviteIn, workspace: Workspace = Depends(require_api_key)) -> dict:
    from datetime import UTC, datetime, timedelta

    token = secrets.token_urlsafe(24)
    async with get_session() as session:
        row = Invite(
            workspace_id=workspace.id,
            email=payload.email.strip().lower(),
            role=payload.role,
            token_hash=hashlib.sha256(token.encode("utf-8")).hexdigest(),
            expires_at=datetime.now(UTC) + timedelta(days=7),
        )
        session.add(row)
        await session.commit()
    return {
        "email": payload.email.strip().lower(),
        "role": payload.role,
        "invite_url": f"/invite?token={token}",
        "expires_in_days": 7,
    }


@app.post("/api/v1/invites/accept")
async def accept_invite(payload: InviteAcceptIn) -> dict:
    from datetime import UTC, datetime

    token_hash = hashlib.sha256(payload.token.strip().encode("utf-8")).hexdigest()
    async with get_session() as session:
        invite = await session.scalar(select(Invite).where(Invite.token_hash == token_hash))
        if invite is None or invite.used_at is not None:
            raise HTTPException(status_code=404, detail="Invite is invalid or already used")
        if invite.expires_at and invite.expires_at < datetime.now(UTC):
            raise HTTPException(status_code=410, detail="Invite has expired")
        existing = await session.scalar(select(User.id).where(User.email == invite.email))
        if existing is not None:
            raise HTTPException(status_code=409, detail="That email already has an account")
        session.add(
            User(
                workspace_id=invite.workspace_id,
                email=invite.email,
                role=invite.role,
                password_hash=hash_password(payload.password),
            )
        )
        invite.used_at = datetime.now(UTC)
        workspace = await session.get(Workspace, invite.workspace_id)
        email = invite.email
        name = workspace.name if workspace else "workspace"
        await session.commit()
    return {"ok": True, "email": email, "workspace": name}


@app.post("/api/v1/inbox/{channel}", status_code=201)
async def receive_inbox(
    channel: str,
    request: Request,
    workspace: Workspace = Depends(require_api_key),
) -> dict:
    if channel not in ("email", "sms"):
        raise HTTPException(status_code=422, detail="channel must be email or sms")
    try:
        payload = await request.json()
    except Exception:
        form = await request.form()
        payload = dict(form)
    sender = str(payload.get("from") or payload.get("sender") or "")[:320]
    subject = str(payload.get("subject") or "")[:320]
    body = str(payload.get("body") or payload.get("text") or payload.get("message") or "")[:20000]
    async with get_session() as session:
        row = InboxMessage(
            workspace_id=workspace.id, channel=channel, sender=sender, subject=subject, body=body
        )
        session.add(row)
        await session.commit()
        await session.refresh(row)
        data = {
            "id": str(row.id),
            "channel": row.channel,
            "sender": row.sender,
            "subject": row.subject,
            "body": row.body,
            "received_at": row.received_at.isoformat() if row.received_at else "",
        }
    return data


@app.get("/api/v1/inbox")
async def list_inbox(workspace: Workspace = Depends(require_api_key)) -> dict:
    async with get_session() as session:
        rows = (
            await session.execute(
                select(InboxMessage)
                .where(InboxMessage.workspace_id == workspace.id)
                .order_by(InboxMessage.received_at.desc())
                .limit(50)
            )
        ).scalars().all()
        items = [
            {
                "id": str(m.id),
                "channel": m.channel,
                "sender": m.sender,
                "subject": m.subject,
                "body": m.body,
                "received_at": m.received_at.isoformat() if m.received_at else "",
            }
            for m in rows
        ]
        await session.commit()
    return {"messages": items}


@app.post("/api/v1/test-data")
async def generate_test_data(payload: TestDataIn) -> dict:
    import random
    from datetime import date, timedelta

    first = ["Avery", "Jordan", "Riya", "Noah", "Mira", "Ethan", "Zara", "Kai"]
    last = ["Sharma", "Chen", "Patel", "Garcia", "Muller", "Okafor", "Silva", "Kim"]
    values: list[str] = []
    for _ in range(payload.count):
        if payload.kind == "email":
            values.append(f"qa+{secrets.token_hex(3)}@example.test")
        elif payload.kind == "name":
            values.append(f"{random.choice(first)} {random.choice(last)}")
        elif payload.kind == "phone":
            values.append(f"+1 555 01{random.randint(0, 99):02d}")
        elif payload.kind == "card":
            values.append("4242 4242 4242 4242")
        elif payload.kind == "uuid":
            values.append(str(uuid.uuid4()))
        elif payload.kind == "date":
            values.append((date.today() + timedelta(days=random.randint(0, 30))).isoformat())
        else:
            values.append("".join(random.choice("abcdefghijklmnopqrstuvwxyz ") for _ in range(40)).strip())
    return {"kind": payload.kind, "values": values}


@app.get("/api/v1/admin/overview")
async def admin_overview(_: None = Depends(require_admin)) -> dict:
    from sqlalchemy import func as _func

    async with get_session() as session:
        workspaces = (await session.execute(select(Workspace).order_by(Workspace.created_at))).scalars().all()
        items = []
        totals = {"workspaces": len(workspaces), "runs": 0, "users": 0, "audits_used": 0, "cost_usd": 0.0}
        for ws in workspaces:
            usage = await get_usage(session, ws.id)
            runs = await session.scalar(select(_func.count(Run.id)).where(Run.workspace_id == ws.id)) or 0
            users = await session.scalar(select(_func.count(User.id)).where(User.workspace_id == ws.id)) or 0
            keys = await session.scalar(
                select(_func.count(ApiKey.id)).where(ApiKey.workspace_id == ws.id, ApiKey.revoked.is_(False))
            ) or 0
            items.append(
                {
                    "id": str(ws.id),
                    "name": ws.name,
                    "slug": ws.slug,
                    "plan": ws.plan,
                    "limit": ws.monthly_audit_limit,
                    "used": usage.audits_used,
                    "tokens_in": usage.tokens_in,
                    "tokens_out": usage.tokens_out,
                    "cost_usd": round(usage.cost_usd, 4),
                    "runs": runs,
                    "users": users,
                    "keys": keys,
                    "created_at": ws.created_at.isoformat() if ws.created_at else "",
                }
            )
            totals["runs"] += runs
            totals["users"] += users
            totals["audits_used"] += usage.audits_used
            totals["cost_usd"] = round(totals["cost_usd"] + usage.cost_usd, 4)
        recent = (
            await session.execute(
                select(Run, Workspace.name)
                .join(Workspace, Workspace.id == Run.workspace_id)
                .order_by(Run.created_at.desc())
                .limit(20)
            )
        ).all()
        runs = [
            {
                "id": str(run.id),
                "workspace": name,
                "url": run.url,
                "product": run.product,
                "status": run.status,
                "counts": (run.stats or {}).get("counts") or {},
                "created_at": run.created_at.isoformat() if run.created_at else "",
            }
            for run, name in recent
        ]
        await session.commit()
    return {
        "totals": totals,
        "workspaces": items,
        "recent_runs": runs,
        "config": {
            "github_app": github_app.configured(),
            "stripe": billing.stripe_enabled(),
            "razorpay": billing.razorpay_enabled(),
            "mailpit": bool(settings.mailpit_api_url),
        },
    }


@app.get("/api/v1/admin/stats")
async def admin_stats(_: None = Depends(require_admin)) -> dict:
    from datetime import UTC, datetime, timedelta

    now = datetime.now(UTC)
    start = (now - timedelta(days=13)).replace(hour=0, minute=0, second=0, microsecond=0)
    async with get_session() as session:
        workspaces = (await session.execute(select(Workspace))).scalars().all()
        plan_counts: dict[str, int] = {}
        for ws in workspaces:
            plan_counts[ws.plan] = plan_counts.get(ws.plan, 0) + 1

        buckets: dict[str, dict] = {}
        for offset in range(14):
            day = (start + timedelta(days=offset)).date().isoformat()
            buckets[day] = {"date": day, "pass": 0, "fail": 0, "blocked": 0, "runs": 0}

        runs = (
            await session.execute(select(Run).where(Run.created_at >= start))
        ).scalars().all()
        pass_total = fail_total = blocked_total = 0
        durations: list[float] = []
        for run in runs:
            if run.created_at is None:
                continue
            bucket = buckets.get(run.created_at.date().isoformat())
            if bucket is None:
                continue
            counts = (run.stats or {}).get("counts") or {}
            passed = int(counts.get("PASS", 0) or 0)
            failed = int(counts.get("FAIL", 0) or 0)
            blocked = int(counts.get("BLOCKED", 0) or 0)
            bucket["pass"] += passed
            bucket["fail"] += failed
            bucket["blocked"] += blocked
            bucket["runs"] += 1
            pass_total += passed
            fail_total += failed
            blocked_total += blocked
            if run.elapsed_sec:
                durations.append(float(run.elapsed_sec))

        status_rows = (
            await session.execute(select(Run.status, func.count(Run.id)).group_by(Run.status))
        ).all()
        await session.commit()

    total_cases = pass_total + fail_total + blocked_total
    return {
        "daily": list(buckets.values()),
        "plan_mix": [
            {"plan": plan, "count": count} for plan, count in sorted(plan_counts.items())
        ],
        "statuses": {status: int(count) for status, count in status_rows},
        "pass_rate": round(pass_total / total_cases, 4) if total_cases else 0.0,
        "cases": {"pass": pass_total, "fail": fail_total, "blocked": blocked_total},
        "avg_duration_sec": round(sum(durations) / len(durations), 1) if durations else 0.0,
    }


@app.get("/api/v1/admin/users")
async def admin_all_users(_: None = Depends(require_admin)) -> dict:
    async with get_session() as session:
        rows = (
            await session.execute(
                select(User, Workspace.name, Workspace.plan)
                .join(Workspace, Workspace.id == User.workspace_id)
                .order_by(User.created_at.desc())
            )
        ).all()
        users = [
            {
                "id": str(user.id),
                "email": user.email,
                "role": user.role,
                "has_password": bool(user.password_hash),
                "workspace": workspace_name,
                "workspace_id": str(user.workspace_id),
                "plan": plan,
                "created_at": user.created_at.isoformat() if user.created_at else "",
            }
            for user, workspace_name, plan in rows
        ]
        await session.commit()
    return {"users": users}


@app.get("/api/v1/admin/runs")
async def admin_all_runs(
    limit: int = 50, _: None = Depends(require_admin)
) -> dict:
    limit = max(1, min(limit, 200))
    async with get_session() as session:
        rows = (
            await session.execute(
                select(Run, Workspace.name)
                .join(Workspace, Workspace.id == Run.workspace_id)
                .order_by(Run.created_at.desc())
                .limit(limit)
            )
        ).all()
        runs = [
            {
                "id": str(run.id),
                "workspace": name,
                "url": run.url,
                "product": run.product,
                "status": run.status,
                "counts": (run.stats or {}).get("counts") or {},
                "elapsed_sec": run.elapsed_sec,
                "created_at": run.created_at.isoformat() if run.created_at else "",
            }
            for run, name in rows
        ]
        await session.commit()
    return {"runs": runs}


@app.patch("/api/v1/admin/workspaces/{workspace_id}")
async def admin_update_workspace(
    workspace_id: uuid.UUID,
    payload: AdminWorkspaceUpdate,
    _: None = Depends(require_admin),
) -> dict:
    async with get_session() as session:
        ws = await session.get(Workspace, workspace_id)
        if ws is None:
            raise HTTPException(status_code=404, detail="Workspace not found")
        if payload.plan is not None:
            ws.plan = payload.plan
            if payload.monthly_audit_limit is None:
                ws.monthly_audit_limit = 5 if payload.plan == "trial" else billing.PLAN_LIMITS.get(payload.plan, ws.monthly_audit_limit)
        if payload.monthly_audit_limit is not None:
            ws.monthly_audit_limit = payload.monthly_audit_limit
        if payload.add_audits:
            ws.monthly_audit_limit += payload.add_audits
        usage = await get_usage(session, ws.id)
        if payload.reset_usage:
            usage.audits_used = 0
        await session.commit()
        data = {
            "id": str(ws.id),
            "plan": ws.plan,
            "limit": ws.monthly_audit_limit,
            "used": usage.audits_used,
        }
    return data


@app.get("/api/v1/admin/workspaces/{workspace_id}/users")
async def admin_list_users(
    workspace_id: uuid.UUID, _: None = Depends(require_admin)
) -> dict:
    async with get_session() as session:
        rows = (
            await session.execute(
                select(User).where(User.workspace_id == workspace_id).order_by(User.id)
            )
        ).scalars().all()
        users = [
            {
                "id": str(u.id),
                "email": u.email,
                "role": u.role,
                "has_password": bool(u.password_hash),
                "created_at": u.created_at.isoformat() if u.created_at else "",
            }
            for u in rows
        ]
        await session.commit()
    return {"users": users}


@app.post("/api/v1/admin/workspaces/{workspace_id}/users", status_code=201)
async def admin_add_user(
    workspace_id: uuid.UUID,
    payload: AdminUserIn,
    _: None = Depends(require_admin),
) -> dict:
    email = payload.email.strip().lower()
    if await find_account(email) is not None:
        raise HTTPException(status_code=409, detail="That email already has an account")
    async with get_session() as session:
        ws = await session.get(Workspace, workspace_id)
        if ws is None:
            raise HTTPException(status_code=404, detail="Workspace not found")
        user = User(
            workspace_id=ws.id,
            email=email,
            role=payload.role,
            password_hash=hash_password(payload.password),
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        data = {
            "id": str(user.id),
            "email": user.email,
            "role": user.role,
            "has_password": True,
            "created_at": user.created_at.isoformat() if user.created_at else "",
        }
    return data


@app.delete("/api/v1/admin/users/{user_id}", status_code=204)
async def admin_delete_user(user_id: uuid.UUID, _: None = Depends(require_admin)) -> None:
    async with get_session() as session:
        user = await session.get(User, user_id)
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")
        count = await session.scalar(
            select(func.count(User.id)).where(User.workspace_id == user.workspace_id)
        ) or 0
        if count <= 1:
            raise HTTPException(status_code=400, detail="Cannot remove the last user in a workspace")
        await session.delete(user)
        await session.commit()


@app.get("/api/v1/admin/workspaces/{workspace_id}/keys")
async def admin_list_keys(
    workspace_id: uuid.UUID, _: None = Depends(require_admin)
) -> dict:
    async with get_session() as session:
        rows = (
            await session.execute(
                select(ApiKey)
                .where(ApiKey.workspace_id == workspace_id)
                .order_by(ApiKey.created_at.desc())
            )
        ).scalars().all()
        keys = [
            {
                "id": str(k.id),
                "name": k.name,
                "prefix": k.prefix,
                "revoked": k.revoked,
                "created_at": k.created_at.isoformat() if k.created_at else "",
                "last_used_at": k.last_used_at.isoformat() if k.last_used_at else None,
            }
            for k in rows
        ]
        await session.commit()
    return {"keys": keys}


@app.post("/api/v1/admin/workspaces/{workspace_id}/keys", status_code=201)
async def admin_create_key(
    workspace_id: uuid.UUID, payload: AdminKeyIn, _: None = Depends(require_admin)
) -> dict:
    async with get_session() as session:
        ws = await session.get(Workspace, workspace_id)
        if ws is None:
            raise HTTPException(status_code=404, detail="Workspace not found")
        raw = generate_api_key()
        session.add(
            ApiKey(
                workspace_id=ws.id,
                name=payload.name.strip(),
                prefix=key_prefix(raw),
                key_hash=hash_api_key(raw),
            )
        )
        await session.commit()
    return {"api_key": raw, "prefix": key_prefix(raw), "note": "Shown once."}


@app.delete("/api/v1/admin/keys/{key_id}", status_code=204)
async def admin_revoke_key(key_id: uuid.UUID, _: None = Depends(require_admin)) -> None:
    async with get_session() as session:
        key = await session.get(ApiKey, key_id)
        if key is None:
            raise HTTPException(status_code=404, detail="API key not found")
        key.revoked = True
        await session.commit()


@app.get("/api/v1/billing/status", include_in_schema=False)
async def billing_status(workspace: Workspace = Depends(require_api_key)) -> dict:
    return {
        "plan": workspace.plan,
        "limits": billing.PLAN_LIMITS,
        "plans_inr": billing.PLAN_PRICES_INR,
        "stripe": {
            "configured": billing.stripe_enabled(),
            "test_mode": billing.stripe_test_mode(),
        },
        "razorpay": {
            "configured": billing.razorpay_enabled(),
            "test_mode": billing.razorpay_test_mode(),
        },
    }


@app.post("/api/v1/billing/checkout", include_in_schema=False)
async def billing_checkout(
    payload: CheckoutIn, workspace: Workspace = Depends(require_api_key)
) -> dict:
    plan = payload.plan
    if billing.stripe_enabled():
        try:
            url = await billing.stripe_checkout(workspace, plan)
        except ValueError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        return {"provider": "stripe", "checkout_url": url, "test_mode": billing.stripe_test_mode()}
    if billing.razorpay_enabled():
        try:
            order = await billing.razorpay_order(workspace, plan)
        except ValueError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        return {"provider": "razorpay", **order, "test_mode": billing.razorpay_test_mode()}
    raise HTTPException(
        status_code=503,
        detail="No billing provider configured. Set STRIPE_SECRET_KEY + price ids, or RAZORPAY_KEY_ID/SECRET.",
    )


@app.post("/api/v1/webhooks/billing/stripe", include_in_schema=False)
async def stripe_webhook(request: Request) -> dict:
    raw = await request.body()
    if not billing.verify_stripe_signature(raw, request.headers.get("stripe-signature")):
        raise HTTPException(status_code=400, detail="Invalid Stripe signature")
    import json as _json

    try:
        event = _json.loads(raw)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail="Invalid JSON") from exc
    target = billing.plan_from_event(event, "stripe")
    if target is None:
        return {"ok": True, "ignored": True}
    workspace_id, plan = target
    async with get_session() as session:
        workspace = await session.get(Workspace, uuid.UUID(workspace_id))
        if workspace is None:
            raise HTTPException(status_code=404, detail="Workspace not found")
        workspace.plan = plan
        workspace.monthly_audit_limit = billing.PLAN_LIMITS[plan]
        await session.commit()
    return {"ok": True, "plan": plan}


@app.post("/api/v1/webhooks/billing/razorpay", include_in_schema=False)
async def razorpay_webhook(request: Request) -> dict:
    raw = await request.body()
    if not billing.verify_razorpay_signature(raw, request.headers.get("x-razorpay-signature")):
        raise HTTPException(status_code=400, detail="Invalid Razorpay signature")
    import json as _json

    try:
        event = _json.loads(raw)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail="Invalid JSON") from exc
    target = billing.plan_from_event(event, "razorpay")
    if target is None:
        return {"ok": True, "ignored": True}
    workspace_id, plan = target
    async with get_session() as session:
        workspace = await session.get(Workspace, uuid.UUID(workspace_id))
        if workspace is None:
            raise HTTPException(status_code=404, detail="Workspace not found")
        workspace.plan = plan
        workspace.monthly_audit_limit = billing.PLAN_LIMITS[plan]
        await session.commit()
    return {"ok": True, "plan": plan}


@app.get("/api/v1/domains")
async def list_domains(workspace: Workspace = Depends(require_api_key)) -> dict:
    async with get_session() as session:
        rows = (
            await session.execute(
                select(VerifiedDomain)
                .where(VerifiedDomain.workspace_id == workspace.id)
                .order_by(VerifiedDomain.created_at)
            )
        ).scalars().all()
        items = [
            {
                "id": str(d.id),
                "domain": d.domain,
                "token": d.token,
                "verified": d.verified_at is not None,
            }
            for d in rows
        ]
        await session.commit()
    return {"domains": items}


@app.post("/api/v1/domains", status_code=201)
async def create_domain(payload: DomainIn, workspace: Workspace = Depends(require_api_key)) -> dict:
    domain = payload.domain.strip().lower()
    token = f"zentriq-verify={uuid.uuid4().hex}"
    async with get_session() as session:
        exists = await session.scalar(
            select(VerifiedDomain.id).where(
                VerifiedDomain.workspace_id == workspace.id, VerifiedDomain.domain == domain
            )
        )
        if exists:
            raise HTTPException(status_code=409, detail="Domain already added")
        row = VerifiedDomain(workspace_id=workspace.id, domain=domain, token=token)
        session.add(row)
        await session.commit()
        await session.refresh(row)
        data = {"id": str(row.id), "domain": row.domain, "token": row.token, "verified": False}
    return data


@app.post("/api/v1/domains/{domain_id}/verify")
async def verify_domain(domain_id: uuid.UUID, workspace: Workspace = Depends(require_api_key)) -> dict:
    import dns.resolver

    async with get_session() as session:
        row = await session.get(VerifiedDomain, domain_id)
        if row is None or row.workspace_id != workspace.id:
            raise HTTPException(status_code=404, detail="Domain not found")
        try:
            answers = dns.resolver.resolve(row.domain, "TXT", lifetime=8)
            records = []
            for answer in answers:
                records.append("".join(part.decode() for part in answer.strings))
            found = any(row.token in record for record in records)
        except Exception:  # noqa: BLE001
            found = False
        if not found:
            raise HTTPException(
                status_code=400,
                detail=f"TXT record not found. Add TXT {row.domain} = {row.token}",
            )
        from datetime import UTC, datetime

        row.verified_at = datetime.now(UTC)
        await session.commit()
    return {"id": str(domain_id), "verified": True}


@app.delete("/api/v1/domains/{domain_id}", status_code=204)
async def delete_domain(domain_id: uuid.UUID, workspace: Workspace = Depends(require_api_key)) -> None:
    async with get_session() as session:
        row = await session.get(VerifiedDomain, domain_id)
        if row is None or row.workspace_id != workspace.id:
            raise HTTPException(status_code=404, detail="Domain not found")
        await session.delete(row)
        await session.commit()


@app.get("/api/v1/mailpit")
async def mailpit_messages(workspace: Workspace = Depends(require_api_key)) -> dict:
    """Latest messages from the self-hosted Mailpit inbox, with OTP/link extraction."""
    import re as _re

    base = settings.mailpit_api_url.rstrip("/")
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{base}/api/v1/messages?limit=25")
        if response.status_code != 200:
            return {"configured": False, "messages": []}
        data = response.json()
    except Exception:  # noqa: BLE001
        return {"configured": False, "messages": []}

    messages = []
    for item in data.get("messages") or data.get("Messages") or []:
        sender = item.get("From") or {}
        recipient = item.get("To") or []
        text = f"{item.get('Subject', '')} {item.get('Snippet', '')}"
        code = None
        match = _re.search(r"\b(\d{4,8})\b", text)
        if match:
            code = match.group(1)
        link = None
        link_match = _re.search(r"https?://[^\s\"']+", text)
        if link_match:
            link = link_match.group(0)
        messages.append(
            {
                "id": item.get("ID"),
                "from": sender.get("Address") if isinstance(sender, dict) else str(sender),
                "to": recipient[0].get("Address") if recipient and isinstance(recipient[0], dict) else "",
                "subject": item.get("Subject") or "",
                "snippet": item.get("Snippet") or "",
                "created": item.get("Created") or "",
                "code": code,
                "link": link,
            }
        )
    return {"configured": True, "messages": messages}


@app.get("/api/v1/admin-credentials")
async def get_admin_credentials(workspace: Workspace = Depends(require_api_key)) -> dict:
    current = dict((workspace.settings or {}).get("admin_login") or {})
    return {
        "configured": bool(current.get("username") and current.get("password_enc")),
        "url": current.get("url") or "",
        "username": current.get("username") or "",
        "username_selector": current.get("username_selector") or "",
        "password_selector": current.get("password_selector") or "",
        "submit_selector": current.get("submit_selector") or "",
    }


@app.put("/api/v1/admin-credentials")
async def save_admin_credentials(
    payload: AdminLoginIn, workspace: Workspace = Depends(require_api_key)
) -> dict:
    async with get_session() as session:
        ws = await session.get(Workspace, workspace.id)
        if ws is None:
            raise HTTPException(status_code=404, detail="Workspace not found")
        settings_now = dict(ws.settings or {})
        current = dict(settings_now.get("admin_login") or {})
        password_enc = current.get("password_enc") or ""
        if payload.password:
            password_enc = encrypt(payload.password)
        if not password_enc:
            raise HTTPException(status_code=422, detail="Password is required the first time")
        current.update(
            {
                "url": payload.url.strip(),
                "username": payload.username.strip(),
                "password_enc": password_enc,
                "username_selector": payload.username_selector.strip(),
                "password_selector": payload.password_selector.strip(),
                "submit_selector": payload.submit_selector.strip(),
            }
        )
        settings_now["admin_login"] = current
        ws.settings = settings_now
        await session.commit()
    return {
        "configured": True,
        "url": current["url"],
        "username": current["username"],
        "username_selector": current["username_selector"],
        "password_selector": current["password_selector"],
        "submit_selector": current["submit_selector"],
    }


@app.delete("/api/v1/admin-credentials", status_code=204)
async def delete_admin_credentials(workspace: Workspace = Depends(require_api_key)) -> None:
    async with get_session() as session:
        ws = await session.get(Workspace, workspace.id)
        if ws is None:
            raise HTTPException(status_code=404, detail="Workspace not found")
        settings_now = dict(ws.settings or {})
        settings_now.pop("admin_login", None)
        ws.settings = settings_now
        await session.commit()




_auth_hits: dict[str, list[float]] = defaultdict(list)


def _auth_rate_ok(kind: str, ip: str, limit: int = 5) -> bool:
    key = f"{kind}:{ip}"
    now = time.time()
    hits = [t for t in _auth_hits[key] if now - t < 3600]
    if len(hits) >= limit:
        _auth_hits[key] = hits
        return False
    hits.append(now)
    _auth_hits[key] = hits
    return True


@app.post("/api/v1/auth/signup", status_code=201)
async def signup(payload: SignupRequest, request: Request) -> dict:
    ip = request.client.host if request.client else "unknown"
    if not _auth_rate_ok("signup", ip):
        raise HTTPException(status_code=429, detail="Too many signups from this address; try again later.")
    email = payload.email.strip().lower()
    if await find_account(email) is not None:
        raise HTTPException(status_code=409, detail="An account with this email already exists. Sign in instead.")
    workspace, raw_key = await create_account(email, hash_password(payload.password), payload.org_name.strip())
    return {
        "api_key": raw_key,
        "workspace": {"id": str(workspace.id), "name": workspace.name},
        "note": "Store this key; the console keeps it in localStorage.",
    }


@app.post("/api/v1/auth/login")
async def login(payload: LoginRequest, request: Request) -> dict:
    ip = request.client.host if request.client else "unknown"
    if not _auth_rate_ok("login", ip, limit=10):
        raise HTTPException(status_code=429, detail="Too many attempts; try again later.")
    found = await find_account(payload.email)
    if found is None or not verify_password(payload.password, found[0].password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    user, workspace = found
    raw_key = await mint_api_key(workspace.id)
    return {
        "api_key": raw_key,
        "workspace": {"id": str(workspace.id), "name": workspace.name},
        "email": user.email,
    }


RESET_GENERIC_DETAIL = "If an account exists for that email, a password reset link has been sent."
RESET_TOKEN_TTL = timedelta(hours=1)


def _send_reset_email_sync(to_email: str, reset_url: str) -> None:
    cfg = get_settings()
    msg = EmailMessage()
    msg["Subject"] = "Reset your Zentriq password"
    msg["From"] = cfg.zentriq_smtp_from
    msg["To"] = to_email
    msg.set_content(
        "We received a request to reset the password for your Zentriq account.\n\n"
        f"Open this link within 1 hour to choose a new password:\n{reset_url}\n\n"
        "If you did not request this, ignore this email — your password stays unchanged."
    )
    with smtplib.SMTP(cfg.zentriq_smtp_host, cfg.zentriq_smtp_port, timeout=10) as smtp:
        if cfg.zentriq_smtp_tls:
            smtp.starttls()
        if cfg.zentriq_smtp_username:
            smtp.login(cfg.zentriq_smtp_username, cfg.zentriq_smtp_password)
        smtp.send_message(msg)


@app.post("/api/v1/auth/password-reset/request")
async def request_password_reset(payload: PasswordResetRequestIn, request: Request) -> dict:
    """Always returns the same generic message (no account enumeration)."""
    if not _auth_rate_ok("pwreset-request", _client_ip(request), limit=5):
        raise HTTPException(status_code=429, detail="Too many reset requests; try again later.")
    email = payload.email.strip().lower()
    found = await find_account(email)
    if found is not None and found[0].password_hash:
        user = found[0]
        raw_token = generate_reset_token()
        now = datetime.now(UTC)
        async with get_session() as session:
            await session.execute(
                update(PasswordResetToken)
                .where(
                    PasswordResetToken.user_id == user.id,
                    PasswordResetToken.used_at.is_(None),
                )
                .values(used_at=now)
            )
            session.add(
                PasswordResetToken(
                    user_id=user.id,
                    token_hash=hash_reset_token(raw_token),
                    expires_at=now + RESET_TOKEN_TTL,
                )
            )
            await session.commit()
        base = (get_settings().public_base_url or "").rstrip("/")
        reset_url = f"{base}/reset-password?token={quote(raw_token, safe='')}"
        try:
            await asyncio.to_thread(_send_reset_email_sync, email, reset_url)
        except Exception as exc:  # noqa: BLE001 - delivery failure must not leak account state
            log.warning("password reset email to %s failed: %s", email, type(exc).__name__)
    return {"detail": RESET_GENERIC_DETAIL}


@app.post("/api/v1/auth/password-reset/confirm")
async def confirm_password_reset(payload: PasswordResetConfirmIn, request: Request) -> dict:
    if not _auth_rate_ok("pwreset-confirm", _client_ip(request), limit=10):
        raise HTTPException(status_code=429, detail="Too many attempts; try again later.")
    digest = hash_reset_token(payload.token)
    now = datetime.now(UTC)
    async with get_session() as session:
        row = await session.scalar(
            select(PasswordResetToken).where(PasswordResetToken.token_hash == digest)
        )
        if row is None or not reset_token_usable(row.expires_at, row.used_at, now):
            raise HTTPException(status_code=400, detail="This reset link is invalid or has expired.")
        user = await session.get(User, row.user_id)
        if user is None:
            raise HTTPException(status_code=400, detail="This reset link is invalid or has expired.")
        user.password_hash = hash_password(payload.password)
        row.used_at = now
        await session.execute(
            update(PasswordResetToken)
            .where(
                PasswordResetToken.user_id == row.user_id,
                PasswordResetToken.used_at.is_(None),
            )
            .values(used_at=now)
        )
        await session.commit()
    return {"detail": "Password updated. Sign in with your new password."}


# ---------------------------------------------------------------------------
# Google Sign-In (optional). Email/password above stays the always-on path.
# ---------------------------------------------------------------------------

_oauth_connect: dict[str, tuple[float, dict]] = {}
CONNECT_TTL_SEC = 600.0


def _stash_connect_token(payload: dict) -> str:
    """One-time, hashed, 10-minute connect token; consumed on exchange."""
    now = time.time()
    for stale in [k for k, (exp, _) in _oauth_connect.items() if exp < now]:
        _oauth_connect.pop(stale, None)
    token = "zq_connect_" + secrets.token_urlsafe(24)
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    _oauth_connect[digest] = (now + CONNECT_TTL_SEC, payload)
    return token


def _pop_connect_token(token: str) -> dict | None:
    digest = hashlib.sha256((token or "").strip().encode("utf-8")).hexdigest()
    entry = _oauth_connect.pop(digest, None)
    if entry is None:
        return None
    expires, payload = entry
    if expires < time.time():
        return None
    return payload


@app.get("/api/v1/auth/providers")
async def auth_providers() -> dict:
    """Truthful state for the auth pages: buttons show only when configured."""
    return {"google": google_oauth.configured(), "github": github_oauth.configured()}


@app.get("/auth/google", include_in_schema=False)
async def google_signin() -> RedirectResponse:
    if not google_oauth.configured():
        return RedirectResponse(
            "/login?oauth_error=" + quote("Google sign-in is not configured on this deployment")
        )
    return RedirectResponse(google_oauth.authorize_url(google_oauth.make_state()))


@app.get("/auth/github", include_in_schema=False)
async def github_signin() -> RedirectResponse:
    if not github_oauth.configured():
        return RedirectResponse(
            "/login?oauth_error=" + quote("GitHub sign-in is not configured on this deployment")
        )
    return RedirectResponse(github_oauth.authorize_url(github_oauth.make_state()))


@app.get("/auth/github/callback", include_in_schema=False)
async def github_callback(
    request: Request, code: str = "", state: str = "", error: str = ""
) -> RedirectResponse:
    def fail(message: str) -> RedirectResponse:
        return RedirectResponse("/login?oauth_error=" + quote(message))

    ip = _client_ip(request)
    if not _auth_rate_ok("github", ip, limit=20):
        return fail("Too many GitHub sign-in attempts from this address. Try again later.")
    if error:
        return fail(f"GitHub sign-in was cancelled ({error}).")
    if not code or not state or not github_oauth.verify_state(state):
        return fail("The sign-in link expired or looks tampered with. Start again.")
    try:
        access_token = await github_oauth.exchange_code(code)
        claims = await github_oauth.fetch_identity(access_token)
        workspace, raw_key, created = await github_oauth.upsert_github_user(claims)
    except github_oauth.GitHubAuthError as exc:
        return fail(str(exc))
    except Exception as exc:  # noqa: BLE001 - never leak internals to the browser
        log.warning("GitHub callback failed: %s", exc)
        return fail("GitHub sign-in could not be completed. Try again.")

    connect = _stash_connect_token(
        {
            "workspace_id": str(workspace.id),
            "workspace_name": workspace.name,
            "api_key": raw_key,
            "email": claims.get("email", ""),
        }
    )
    log.info("GitHub sign-in for workspace %s (created=%s)", workspace.id, created)
    return RedirectResponse(f"/app?connect={connect}")


@app.get("/auth/google/callback", include_in_schema=False)
async def google_callback(
    request: Request, code: str = "", state: str = "", error: str = ""
) -> RedirectResponse:
    def fail(message: str) -> RedirectResponse:
        return RedirectResponse("/login?oauth_error=" + quote(message))

    ip = _client_ip(request)
    if not _auth_rate_ok("google", ip, limit=20):
        return fail("Too many Google sign-in attempts from this address. Try again later.")
    if error:
        return fail(f"Google sign-in was cancelled ({error}).")
    if not code or not state or not google_oauth.verify_state(state):
        return fail("The sign-in link expired or looks tampered with. Start again.")
    try:
        tokens = await google_oauth.exchange_code(code)
        claims = google_oauth.verify_id_token(tokens["id_token"])
        workspace, raw_key, created = await google_oauth.upsert_google_user(claims)
    except google_oauth.GoogleAuthError as exc:
        return fail(str(exc))
    except Exception as exc:  # noqa: BLE001 - never leak internals to the browser
        log.warning("Google callback failed: %s", exc)
        return fail("Google sign-in could not be completed. Try again.")

    connect = _stash_connect_token(
        {
            "workspace_id": str(workspace.id),
            "workspace_name": workspace.name,
            "api_key": raw_key,
            "email": str(claims["email"]).strip().lower(),
        }
    )
    log.info("Google sign-in for workspace %s (created=%s)", workspace.id, created)
    # Direct login for both new and returning identities: the account is already
    # provisioned, so the console (and its Get started checklist) is the landing.
    return RedirectResponse(f"/app?connect={connect}")


@app.post("/api/v1/auth/google/exchange")
@app.post("/api/v1/auth/connect/exchange")
async def google_exchange(payload: GoogleExchangeIn) -> dict:
    """Trade the one-time connect token for a workspace API key (single use)."""
    data = _pop_connect_token(payload.token)
    if data is None:
        raise HTTPException(status_code=401, detail="This sign-in link expired. Use Google sign-in again.")
    return {
        "api_key": data["api_key"],
        "workspace": {"id": data["workspace_id"], "name": data["workspace_name"]},
        "email": data.get("email"),
    }


@app.patch("/api/v1/workspace")
async def rename_workspace(payload: WorkspaceRename, workspace: Workspace = Depends(require_api_key)) -> dict:
    async with get_session() as session:
        ws = await session.get(Workspace, workspace.id)
        if ws is not None:
            ws.name = payload.name.strip()
            await session.commit()
    return {"name": payload.name.strip()}


@app.post("/api/v1/workspaces", status_code=201)
async def create_workspace(
    payload: CreateWorkspaceRequest, x_admin_token: str | None = Header(default=None)
) -> dict:
    if not x_admin_token or x_admin_token != settings.zentriq_admin_token:
        raise HTTPException(status_code=403, detail="Valid X-Admin-Token required")
    limit = payload.monthly_audit_limit or settings.zentriq_default_monthly_audits
    workspace, raw_key = await provision_workspace(payload.name, payload.email, payload.plan, limit)
    return {
        "workspace": {"id": str(workspace.id), "name": workspace.name},
        "api_key": raw_key,
        "note": "Store this key now; it is never shown again.",
    }


@app.post("/api/v1/api-keys", status_code=201)
async def create_api_key(
    name: str = "additional", workspace: Workspace = Depends(require_api_key)
) -> dict:
    raw = generate_api_key()
    async with get_session() as session:
        session.add(
            ApiKey(workspace_id=workspace.id, name=name[:60], prefix=key_prefix(raw), key_hash=hash_api_key(raw))
        )
        await session.commit()
    return {"api_key": raw, "prefix": key_prefix(raw), "note": "Store this key now; it is never shown again."}


# ---------------------------------------------------------------------------
# Audits
# ---------------------------------------------------------------------------


@app.post("/api/v1/runs", status_code=202)
async def create_run(payload: CreateRunRequest, workspace: Workspace = Depends(require_api_key)) -> dict:
    try:
        run = await create_run_record(workspace, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RunConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc

    await run_queue.enqueue(run.id)
    return {
        "run_id": str(run.id),
        "status": "QUEUED",
        "events_url": f"/api/v1/runs/{run.id}/events",
        "poll_url": f"/api/v1/runs/{run.id}",
    }


def _run_summary(run: Run) -> dict:
    counts = (run.stats or {}).get("counts")
    if not counts and run.plan:
        counts = {"PASS": 0, "FAIL": 0, "BLOCKED": 0, "NOT_RUN": 0, "TOTAL": 0}
        for case in run.plan.get("test_cases", []):
            status = case.get("status", "NOT_RUN")
            counts[status] = counts.get(status, 0) + 1
            counts["TOTAL"] += 1
    return {
        "id": str(run.id),
        "url": run.url,
        "status": run.status,
        "role_or_state": run.role_or_state,
        "created_at": run.created_at.isoformat() if run.created_at else "",
        "started_at": run.started_at.isoformat() if run.started_at else None,
        "finished_at": run.finished_at.isoformat() if run.finished_at else None,
        "elapsed_sec": run.elapsed_sec,
        "counts": counts or {},
        "tokens_in": run.tokens_in,
        "tokens_out": run.tokens_out,
        "cost_usd": round(run.cost_usd or 0.0, 4),
        "error": run.error,
        "product": run.product,
        "depth": int((run.config or {}).get("depth", 1) or 1),
        "stats": run.stats or {},
        "gate": (run.stats or {}).get("gate"),
    }


def _summarize_runs(rows: list[tuple[str, dict | None]]) -> dict:
    """Aggregate workspace run health from stored run stats (truthful totals)."""
    summary: dict = {
        "total_runs": 0,
        "completed_runs": 0,
        "failed_runs": 0,
        "active_runs": 0,
        "checks_passed": 0,
        "checks_failed": 0,
        "checks_blocked": 0,
        "checks_not_run": 0,
        "checks_total": 0,
        "pass_rate_pct": None,
    }
    def _count(values: dict, key: str) -> int:
        try:
            return max(0, int(values.get(key) or 0))
        except (TypeError, ValueError):
            return 0

    for status, stats in rows:
        summary["total_runs"] += 1
        if status == "COMPLETED":
            summary["completed_runs"] += 1
        elif status == "FAILED":
            summary["failed_runs"] += 1
        elif status in ("QUEUED", "RUNNING"):
            summary["active_runs"] += 1
        counts = (stats or {}).get("counts") if isinstance(stats, dict) else None
        if not isinstance(counts, dict):
            continue

        passed, failed = _count(counts, "PASS"), _count(counts, "FAIL")
        blocked, not_run = _count(counts, "BLOCKED"), _count(counts, "NOT_RUN")
        total = _count(counts, "TOTAL") or (passed + failed + blocked + not_run)
        summary["checks_passed"] += passed
        summary["checks_failed"] += failed
        summary["checks_blocked"] += blocked
        summary["checks_not_run"] += not_run
        summary["checks_total"] += total
    executed = summary["checks_passed"] + summary["checks_failed"] + summary["checks_blocked"]
    if executed:
        summary["pass_rate_pct"] = round(summary["checks_passed"] / executed * 100, 1)
    return summary


def _normalize_pr_webhook(data: dict, github_event: str | None = None) -> dict:
    """Accept both the preview webhook payload and GitHub pull_request/deployment events."""
    if data.get("preview_url"):
        return dict(data)
    event = (github_event or "").lower()
    pr = data.get("pull_request") if isinstance(data.get("pull_request"), dict) else {}
    repo_obj = data.get("repository") if isinstance(data.get("repository"), dict) else {}
    deployment_status = (
        data.get("deployment_status") if isinstance(data.get("deployment_status"), dict) else {}
    )
    deployment = data.get("deployment") if isinstance(data.get("deployment"), dict) else {}
    repo = str(repo_obj.get("full_name") or data.get("repo") or "")
    head_sha = ""
    pr_head = pr.get("head")
    if isinstance(pr_head, dict):
        head_sha = str(pr_head.get("sha") or "")
    if not head_sha:
        head_sha = str(data.get("head_sha") or "")
    if not head_sha and isinstance(data.get("check_suite"), dict):
        head_sha = str((data.get("check_suite") or {}).get("head_sha") or "")
    preview = str(
        data.get("preview_url")
        or deployment_status.get("environment_url")
        or deployment_status.get("target_url")
        or (deployment.get("payload") or {}).get("web_url")
        or repo_obj.get("homepage")
        or ""
    )
    if event == "deployment_status" and not preview:
        preview = str((data.get("deployment_status") or {}).get("environment_url") or "")
    if not preview:
        return {}
    return {
        "preview_url": preview,
        "repo": repo,
        "pr_number": int(pr.get("number") or data.get("pr_number") or 0),
        "head_sha": head_sha,
        "title": str(pr.get("title") or data.get("title") or "PR preview audit"),
        "changed_paths": list(data.get("changed_paths") or []),
        "changed_files": list(data.get("changed_files") or []),
        "deleted_files": list(data.get("deleted_files") or []),
        "baseline_url": data.get("baseline_url"),
        "baseline_run_id": data.get("baseline_run_id"),
    }


async def _pr_webhook_handler(
    request: Request,
    x_webhook_token: str | None,
    x_hub_signature_256: str | None,
    x_github_event: str | None,
) -> dict:
    cfg = get_settings()
    raw = await request.body()
    secret = cfg.github_webhook_secret.strip()
    if secret:
        # When a GitHub webhook secret is configured, HMAC signature is mandatory;
        # legacy static tokens are not accepted as a downgrade path.
        if not verify_github_signature(raw, x_hub_signature_256, secret):
            raise HTTPException(status_code=401, detail="Invalid X-Hub-Signature-256 signature")
    else:
        expected = (cfg.zentriq_webhook_token or cfg.zentriq_admin_token or "").strip()
        if not x_webhook_token or not expected or not hmac.compare_digest(x_webhook_token, expected):
            raise HTTPException(status_code=401, detail="Invalid webhook token")
    try:
        data = json.loads((raw or b"{}").decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=400, detail="Webhook body must be valid JSON") from exc
    if not isinstance(data, dict):
        raise HTTPException(status_code=400, detail="Webhook body must be a JSON object")
    normalized = _normalize_pr_webhook(data, x_github_event)
    if not normalized:
        raise HTTPException(
            status_code=422,
            detail="Webhook payload needs preview_url or a GitHub deployment/pull_request event with a preview URL",
        )
    try:
        payload = PrWebhookRequest.model_validate(normalized)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=422, detail=f"Invalid webhook payload: {exc}") from exc

    from .service import get_active_api_key_workspace

    workspace = await get_active_api_key_workspace(cfg.zentriq_bootstrap_api_key)
    if workspace is None:
        raise HTTPException(status_code=503, detail="Bootstrap workspace missing")

    run = await create_run_record(
        workspace,
        CreateRunRequest(
            url=payload.preview_url,
            product="pr",
            context=payload.title or "PR preview audit",
            config={
                "repo": payload.repo,
                "pr_number": payload.pr_number,
                "head_sha": payload.head_sha,
                "changed_paths": payload.changed_paths,
                "changed_files": payload.changed_files,
                "deleted_files": payload.deleted_files,
                "baseline_url": payload.baseline_url,
                "baseline_run_id": payload.baseline_run_id,
                "triggered_by": "github-webhook",
            },
        ),
    )
    await run_queue.enqueue(run.id)
    return {"run_id": str(run.id), "status": "QUEUED", "poll_url": f"/api/v1/runs/{run.id}"}


@app.post("/api/v1/webhooks/pr", status_code=202)
async def pr_webhook(
    request: Request,
    x_webhook_token: str | None = Header(default=None),
    x_hub_signature_256: str | None = Header(default=None),
    x_github_event: str | None = Header(default=None),
) -> dict:
    return await _pr_webhook_handler(request, x_webhook_token, x_hub_signature_256, x_github_event)


@app.post("/api/v1/webhooks/github", status_code=202)
async def github_webhook(
    request: Request,
    x_webhook_token: str | None = Header(default=None),
    x_hub_signature_256: str | None = Header(default=None),
    x_github_event: str | None = Header(default=None),
) -> dict:
    return await _pr_webhook_handler(request, x_webhook_token, x_hub_signature_256, x_github_event)


@app.get("/api/v1/runs")
async def list_runs(workspace: Workspace = Depends(require_api_key), limit: int = 20) -> dict:
    limit = max(1, min(limit, 100))
    async with get_session() as session:
        rows = (
            await session.scalars(
                select(Run)
                .where(Run.workspace_id == workspace.id)
                .order_by(Run.created_at.desc())
                .limit(limit)
            )
        ).all()
        totals = (
            await session.execute(
                select(Run.status, Run.stats).where(Run.workspace_id == workspace.id)
            )
        ).all()
    return {
        "runs": [_run_summary(r) for r in rows],
        "summary": _summarize_runs([(status, stats) for status, stats in totals]),
    }


@app.get("/api/v1/runs/{run_id}")
async def get_run(run_id: str, workspace: Workspace = Depends(require_api_key)) -> dict:
    try:
        rid = uuid.UUID(run_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid run id") from exc

    async with get_session() as session:
        run = await session.get(Run, rid)
        if run is None or run.workspace_id != workspace.id:
            raise HTTPException(status_code=404, detail="Run not found")
        await session.refresh(run)

    return {
        "run": _run_summary(run),
        "plan": run.plan,
        "artifacts": {
            "report": f"/api/v1/runs/{run.id}/artifacts/report",
            "bundle": f"/api/v1/runs/{run.id}/artifacts/bundle",
            "markdown": f"/api/v1/runs/{run.id}/artifacts/markdown",
            "pytest": f"/api/v1/runs/{run.id}/artifacts/pytest",
            "workflow": f"/api/v1/runs/{run.id}/artifacts/workflow",
            "plan_json": f"/api/v1/runs/{run.id}/artifacts/plan_json",
            "selection": f"/api/v1/runs/{run.id}/artifacts/selection",
            "optimization": f"/api/v1/runs/{run.id}/artifacts/optimization",
            "review": f"/api/v1/runs/{run.id}/artifacts/review",
            "optimized_pytest": f"/api/v1/runs/{run.id}/artifacts/optimized_pytest",
            "audit": f"/api/v1/runs/{run.id}/artifacts/audit",
        },
    }


@app.get("/api/v1/runs/{run_id}/audit")
async def get_run_audit(run_id: str, workspace: Workspace = Depends(require_api_key)) -> dict:
    try:
        rid = uuid.UUID(run_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid run id") from exc
    async with get_session() as session:
        run = await session.get(Run, rid)
        if run is None or run.workspace_id != workspace.id:
            raise HTTPException(status_code=404, detail="Run not found")
        row = await session.scalar(select(AuditLog).where(AuditLog.run_id == rid))
    if row is None:
        raise HTTPException(status_code=404, detail="Audit log not available for this run")
    return {
        "audit": row.details
        or {
            "run_id": str(row.run_id),
            "workspace_id": str(row.workspace_id),
            "actor": row.actor,
            "event": row.event,
            "status": row.status,
            "risk_score": row.risk_score,
            "risk_level": row.risk_level,
            "blocked_ssrf": row.blocked_ssrf,
            "injection_attempts": row.injection_attempts,
            "secrets_redacted": row.secrets_redacted,
            "token_usage": {
                "tokens_in": row.tokens_in,
                "tokens_out": row.tokens_out,
                "cost_usd": row.cost_usd,
            },
            "created_at": row.created_at.isoformat() if row.created_at else "",
        }
    }


@app.post("/api/v1/admin/retention/run")
async def admin_run_retention(
    artifact_days: int | None = None,
    history_days: int | None = None,
    x_admin_token: str | None = Header(default=None),
) -> dict:
    expected = settings.zentriq_admin_token
    if not x_admin_token or not hmac.compare_digest(x_admin_token, expected):
        raise HTTPException(status_code=401, detail="Invalid admin token")
    return await run_retention_cleanup(artifact_days=artifact_days, history_days=history_days)


@app.post("/api/v1/runs/{run_id}/suite/run")
async def run_suite(
    run_id: str,
    payload: SuiteRunRequest | None = None,
    workspace: Workspace = Depends(require_api_key),
) -> dict:
    """Execute the exported pytest suite (or selected cases) and return per-case results."""
    try:
        rid = uuid.UUID(run_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid run id") from exc
    async with get_session() as session:
        run = await session.get(Run, rid)
        if run is None or run.workspace_id != workspace.id:
            raise HTTPException(status_code=404, detail="Run not found")
        if run.status != "COMPLETED" or not run.plan:
            raise HTTPException(status_code=409, detail="Run has no completed plan to verify")
        plan = TestPlan.model_validate(run.plan)
    run_dir = settings.runs_dir / str(rid)
    result = await run_generated_suite(
        plan,
        run_dir,
        case_ids=payload.case_ids if payload else None,
    )
    result["run_id"] = str(rid)
    result["ran_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    async with get_session() as session:
        stored = await session.get(Run, rid)
        if stored is not None:
            stats = dict(stored.stats or {})
            stats["last_suite_run"] = {
                "status": result.get("status"),
                "counts": result.get("counts"),
                "duration_ms": result.get("duration_ms"),
                "ran_at": result.get("ran_at"),
            }
            stored.stats = stats
            await session.commit()
    return result


@app.post("/api/v1/runs/{run_id}/fix")
async def fix_run(
    run_id: str,
    payload: FixRequest | None = None,
    workspace: Workspace = Depends(require_api_key),
) -> dict:
    """Generate a grounded patch for the target GitHub repo, push a branch and open a PR."""
    try:
        rid = uuid.UUID(run_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid run id") from exc
    async with get_session() as session:
        run = await session.get(Run, rid)
        if run is None or run.workspace_id != workspace.id:
            raise HTTPException(status_code=404, detail="Run not found")
        if run.status != "COMPLETED" or not run.plan:
            raise HTTPException(status_code=409, detail="Run has no completed plan to fix")
        plan = TestPlan.model_validate(run.plan)
        config = dict(run.config or {})
        ws = await session.get(Workspace, workspace.id)
        ws_settings = (ws.settings or {}) if ws else {}
    repo = ((payload.repo if payload else None) or config.get("repo") or "").strip()
    if not repo:
        raise HTTPException(status_code=400, detail="No GitHub repo configured. Pass repo as owner/name.")
    token = await github_app.repo_token(repo)
    if not token:
        raise HTTPException(status_code=400, detail="GitHub token is not configured (GITHUB_TOKEN or GitHub App).")
    base_branch = (payload.base_branch if payload else None) or config.get("base_branch")
    dry_run = bool(payload.dry_run) if payload else False
    open_pr = bool(payload.open_pr) if payload else True
    llm_cfg = active_llm_config(ws_settings, settings)
    result = await fix_repository(
        plan,
        repo=repo,
        token=token,
        base_branch=base_branch,
        run_id=str(rid),
        dry_run=dry_run,
        open_pr=open_pr,
        model=llm_cfg["healer_model"] or llm_cfg["planner_model"],
        artifact_dir=settings.runs_dir / str(rid),
        llm_provider=llm_cfg["provider"],
        llm_api_key=llm_cfg["workspace_key"] or None,
        llm_base_url=llm_cfg["base_url"],
    )
    result["run_id"] = str(rid)
    result["fixed_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    async with get_session() as session:
        stored = await session.get(Run, rid)
        if stored is not None:
            stats = dict(stored.stats or {})
            stats["last_fix"] = {
                "status": result.get("status"),
                "summary": result.get("summary") or result.get("error"),
                "repo": repo,
                "branch": result.get("branch"),
                "pr": result.get("pr"),
                "files": result.get("files") or [],
                "source": result.get("source") or result.get("error"),
                "fixed_at": result.get("fixed_at"),
            }
            stored.stats = stats
            await session.commit()
    await bus.emit(
        str(rid),
        "fix",
        phase="fix",
        message=str(result.get("summary") or result.get("error") or result.get("status")),
        payload={
            "status": result.get("status"),
            "branch": result.get("branch"),
            "pr": result.get("pr"),
            "files": result.get("files") or [],
        },
    )
    return result


# ---------------------------------------------------------------------------
# SSE
# ---------------------------------------------------------------------------


def _sse(event: dict) -> str:
    return f"event: {event['type']}\ndata: {json.dumps(event, default=str)}\n\n"


@app.get("/api/v1/runs/{run_id}/events/history")
async def run_events_history(
    run_id: str,
    workspace: Workspace = Depends(require_api_key),
    after: int = 0,
) -> dict:
    """Persisted event history for the inspection drawer. SSE remains unchanged."""
    try:
        rid = uuid.UUID(run_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid run id") from exc
    async with get_session() as session:
        run = await session.get(Run, rid)
        if run is None or run.workspace_id != workspace.id:
            raise HTTPException(status_code=404, detail="Run not found")
    return {"events": await bus.replay(str(rid), after_seq=max(0, after))}


@app.get("/api/v1/runs/{run_id}/events")
async def run_events(run_id: str, request: Request) -> StreamingResponse:
    api_key = request.headers.get("x-api-key", "").strip()
    if not api_key:
        auth = request.headers.get("authorization", "")
        if auth.lower().startswith("bearer "):
            api_key = auth[7:].strip()
    if not api_key:
        raise HTTPException(status_code=401, detail="API key required")

    from .service import get_active_api_key_workspace

    workspace = await get_active_api_key_workspace(api_key)
    if workspace is None:
        raise HTTPException(status_code=401, detail="Invalid API key")

    try:
        rid = uuid.UUID(run_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid run id") from exc

    async with get_session() as session:
        run = await session.get(Run, rid)
        if run is None or run.workspace_id != workspace.id:
            raise HTTPException(status_code=404, detail="Run not found")

    async def stream():  # type: ignore[no-untyped-def]
        queue = bus.subscribe(str(rid))
        try:
            history = await bus.replay(str(rid))
            last_seq = 0
            for event in history:
                last_seq = event["seq"]
                yield _sse(event)
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=20)
                except TimeoutError:
                    yield ": keepalive\n\n"
                    async with get_session() as session:
                        current = await session.get(Run, rid)
                    if current is not None and current.status in ("COMPLETED", "FAILED"):
                        break
                    continue
                if event["seq"] <= last_seq:
                    continue
                last_seq = event["seq"]
                yield _sse(event)
                if event["type"] in ("run_completed", "run_failed"):
                    break
        finally:
            bus.unsubscribe(str(rid), queue)

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no", "Connection": "keep-alive"},
    )


# ---------------------------------------------------------------------------
# Artifacts
# ---------------------------------------------------------------------------


ARTIFACT_MAP = {
    "report": ("zentriq_report.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
    "plan_json": ("test_plan.json", "application/json"),
    "markdown": ("specs/test_plan.md", "text/markdown"),
    "pytest": ("tests/test_zentriq_suite.py", "text/x-python"),
    "selection": ("test_selection.json", "application/json"),
    "optimization": ("optimization_report.json", "application/json"),
    "optimized_pytest": ("tests/test_zentriq_optimized.py", "text/x-python"),
    "audit": ("audit.json", "application/json"),
    "review": ("review.json", "application/json"),
    "workflow": (".github/workflows/zentriq.yml", "text/yaml"),
    "landing": ("screenshots/landing.png", "image/png"),
    "visual": ("visual_diff.png", "image/png"),
}


@app.get("/api/v1/runs/{run_id}/artifacts/{name}")
async def download_artifact(
    run_id: str, name: str, workspace: Workspace = Depends(require_api_key)
) -> FileResponse:
    return await _serve_artifact(run_id, name, workspace)


async def _serve_artifact(run_id: str, name: str, workspace: Workspace) -> FileResponse:
    try:
        rid = uuid.UUID(run_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid run id") from exc

    async with get_session() as session:
        run = await session.get(Run, rid)
        if run is None or run.workspace_id != workspace.id:
            raise HTTPException(status_code=404, detail="Run not found")

    run_dir = settings.runs_dir / str(rid)
    host = (urlparse(run.url).hostname or "site").lower()
    host = host[4:] if host.startswith("www.") else host
    slug = re.sub(r"[^a-z0-9_-]+", "_", host).strip("_")[:60] or "site"

    if name == "bundle":
        path = settings.runs_dir / f"zentriq_{rid}.zip"
        media = "application/zip"
        filename = f"{slug}-zentriq-bundle.zip"
    elif name in ARTIFACT_MAP:
        relative, media = ARTIFACT_MAP[name]
        path = run_dir / relative
        filename = f"{slug}-{path.name}"
    else:
        raise HTTPException(status_code=404, detail="Unknown artifact")

    if not path.exists():
        raise HTTPException(status_code=404, detail="Artifact not generated for this run")

    return FileResponse(path, media_type=media, filename=filename)


@app.get("/api/v1/runs/{run_id}/screenshots/{filename}")
async def get_screenshot(run_id: str, filename: str, workspace: Workspace = Depends(require_api_key)):
    if not filename.endswith(".png") or "/" in filename or "\\" in filename:
        raise HTTPException(status_code=400, detail="Invalid screenshot name")
    try:
        rid = uuid.UUID(run_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid run id") from exc
    async with get_session() as session:
        run = await session.get(Run, rid)
        if run is None or run.workspace_id != workspace.id:
            raise HTTPException(status_code=404, detail="Run not found")
    path = settings.runs_dir / str(rid) / "screenshots" / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Screenshot not found")
    return FileResponse(path, media_type="image/png")


# ---------------------------------------------------------------------------
# Public share links (token-gated, read-only, revocable)
# ---------------------------------------------------------------------------

_PUBLIC_CASE_FIELDS = (
    "id", "title", "category", "priority", "status", "healed", "heal_note",
    "locator_strategy", "target_locator", "original_locator", "action_type",
    "expected_result", "actual_result", "preconditions", "steps", "elapsed_ms",
    "technique", "screenshot_path",
)


def _public_case(case: dict) -> dict:
    out = {k: case.get(k) for k in _PUBLIC_CASE_FIELDS if k in case}
    shot = str(out.get("screenshot_path") or "")
    out["screenshot_path"] = Path(shot).name if shot else ""
    out.setdefault("steps", [])
    ment = case.get("mobile") if isinstance(case.get("mobile"), dict) else None
    if ment:
        out["mobile"] = {
            k: ment.get(k)
            for k in ("viewport", "overflow_px", "small_targets", "tap_targets", "samples")
            if k in ment
        }
    return out


async def _load_shared_run(run_id: str, token: str) -> Run:
    try:
        rid = uuid.UUID(run_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Shared report not found") from exc
    async with get_session() as session:
        run = await session.get(Run, rid)
        if run is None:
            raise HTTPException(status_code=404, detail="Shared report not found")
        await session.refresh(run)
    if not share_is_valid((run.stats or {}).get("share"), token):
        raise HTTPException(status_code=404, detail="This shared report link is invalid or expired")
    return run


@app.post("/api/v1/runs/{run_id}/share", tags=["Runs"])
async def create_share_link(
    run_id: str, payload: ShareCreateIn, workspace: Workspace = Depends(require_api_key)
) -> dict:
    try:
        rid = uuid.UUID(run_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid run id") from exc
    async with get_session() as session:
        run = await session.get(Run, rid)
        if run is None or run.workspace_id != workspace.id:
            raise HTTPException(status_code=404, detail="Run not found")
        token, record = new_share_record(payload.expires_days)
        stats = dict(run.stats or {})
        stats["share"] = record
        run.stats = stats
        await session.commit()
    base = (get_settings().public_base_url or "").rstrip("/")
    return {
        "share_url": f"{base}/share/{rid}?token={token}",
        "expires_at": record["expires_at"],
    }


@app.delete("/api/v1/runs/{run_id}/share", tags=["Runs"])
async def revoke_share_link(run_id: str, workspace: Workspace = Depends(require_api_key)) -> dict:
    try:
        rid = uuid.UUID(run_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid run id") from exc
    async with get_session() as session:
        run = await session.get(Run, rid)
        if run is None or run.workspace_id != workspace.id:
            raise HTTPException(status_code=404, detail="Run not found")
        stats = dict(run.stats or {})
        stats.pop("share", None)
        run.stats = stats
        await session.commit()
    return {"revoked": True}


@app.post("/api/v1/runs/{run_id}/code-review/outcomes", tags=["Runs"])
async def record_code_review_outcome(
    run_id: str, payload: CodeReviewOutcomeIn, workspace: Workspace = Depends(require_api_key)
) -> dict:
    """Record a human verdict on one code-review finding (accepted/dismissed/false_positive).

    Outcomes live on the run's stored code-review report and feed evaluation;
    they never mutate the finding itself or the gate that was computed.
    """
    try:
        rid = uuid.UUID(run_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid run id") from exc
    async with get_session() as session:
        run = await session.get(Run, rid)
        if run is None or run.workspace_id != workspace.id:
            raise HTTPException(status_code=404, detail="Run not found")
        stats = dict(run.stats or {})
        review = dict(stats.get("code_review") or {})
        findings = review.get("findings") or []
        if not any(str(f.get("id") or "") == payload.finding_id for f in findings if isinstance(f, dict)):
            raise HTTPException(status_code=404, detail="Finding not found in this run's code review")
        outcomes = dict(review.get("outcomes") or {})
        outcomes[payload.finding_id] = {
            "verdict": payload.verdict,
            "at": datetime.now(UTC).isoformat(),
            "source": "api",
        }
        review["outcomes"] = outcomes
        stats["code_review"] = review
        run.stats = stats
        await session.commit()
    counts: dict[str, int] = {}
    for outcome in outcomes.values():
        verdict = str(outcome.get("verdict") or "")
        counts[verdict] = counts.get(verdict, 0) + 1
    return {
        "finding_id": payload.finding_id,
        "verdict": payload.verdict,
        "outcomes_recorded": len(outcomes),
        "verdict_counts": counts,
    }


@app.get("/api/v1/public/runs/{run_id}", tags=["Runs"])
async def public_run(run_id: str, token: str = "") -> dict:
    run = await _load_shared_run(run_id, token)
    plan = run.plan or {}
    cases = [_public_case(c) for c in (plan.get("test_cases") or []) if isinstance(c, dict)]
    counts = {"TOTAL": len(cases), "PASS": 0, "FAIL": 0, "BLOCKED": 0, "NOT_RUN": 0}
    for case in cases:
        status = str(case.get("status") or "NOT_RUN")
        counts[status] = counts.get(status, 0) + 1
    healed = sum(1 for c in cases if c.get("healed"))
    return {
        "run": {
            "id": str(run.id),
            "url": run.url,
            "product": run.product,
            "status": run.status,
            "role_or_state": run.role_or_state,
            "created_at": run.created_at.isoformat() if run.created_at else "",
            "finished_at": run.finished_at.isoformat() if run.finished_at else None,
            "elapsed_sec": run.elapsed_sec,
            "counts": counts,
            "healed": healed,
            "gate": (run.stats or {}).get("gate"),
        },
        "plan": {
            "product": plan.get("product") or run.product,
            "target_url": plan.get("target_url") or run.url,
            "application_summary": plan.get("application_summary") or "",
            "risk_areas": plan.get("risk_areas") or [],
            "device_name": plan.get("device_name") or "",
            "viewport": plan.get("viewport") or {},
            "test_cases": cases,
        },
    }


@app.get("/api/v1/public/runs/{run_id}/screenshots/{filename}", tags=["Runs"])
async def public_screenshot(run_id: str, filename: str, token: str = ""):
    if "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(status_code=400, detail="Invalid screenshot name")
    run = await _load_shared_run(run_id, token)
    plan = run.plan or {}
    allowed = {"landing.png"}
    for case in plan.get("test_cases") or []:
        if isinstance(case, dict):
            shot = Path(str(case.get("screenshot_path") or "")).name
            if shot:
                allowed.add(shot)
    if filename == "visual_diff.png":
        path = settings.runs_dir / str(run.id) / "visual_diff.png"
    elif filename in allowed:
        path = settings.runs_dir / str(run.id) / "screenshots" / filename
    else:
        raise HTTPException(status_code=404, detail="Screenshot not found")
    if not path.exists():
        raise HTTPException(status_code=404, detail="Screenshot not found")
    return FileResponse(path, media_type="image/png")


# ---------------------------------------------------------------------------
# RAG
# ---------------------------------------------------------------------------


@app.get("/api/v1/rag/search")
async def rag_search(q: str, workspace: Workspace = Depends(require_api_key), top_k: int = 8) -> dict:
    if not q.strip():
        raise HTTPException(status_code=400, detail="Query is required")
    async with get_session() as session:
        results = await retrieve_memories(session, workspace.id, q, top_k=max(1, min(top_k, 25)))
    return {"query": q, "results": results}


def _assign_openapi_tags() -> None:
    """Tag every /api/v1 route in the published schema (HTML pages stay hidden)."""
    mapping = [
        ("/api/v1/public/", "Runs"),
        ("/api/v1/runs", "Runs"),
        ("/api/v1/webhooks", "Webhooks"),
        ("/api/v1/rag", "Memory / RAG"),
        ("/api/v1/assistant", "Assistant"),
        ("/api/v1/auth", "Auth"),
        ("/api/v1/admin-credentials", "Settings"),
        ("/api/v1/admin", "Admin"),
        ("/api/v1/billing", "Billing"),
        ("/api/v1/settings", "Settings"),
        ("/api/v1/integrations", "Integrations"),
        ("/api/v1/applications", "Setup"),
        ("/api/v1/devices", "Setup"),
        ("/api/v1/network", "Setup"),
        ("/api/v1/domains", "Setup"),
        ("/api/v1/schedules", "Automations"),
        ("/api/v1/labels", "Automations"),
        ("/api/v1/test-data", "Automations"),
        ("/api/v1/inbox", "Automations"),
        ("/api/v1/mailpit", "Automations"),
    ]
    for route in app.routes:
        path = getattr(route, "path", "") or ""
        if not path.startswith("/api/v1/"):
            continue
        if getattr(route, "include_in_schema", True) is False:
            continue
        tag = "Workspaces"
        for prefix, name in mapping:
            if path.startswith(prefix):
                tag = name
                break
        route.tags = [tag]


_assign_openapi_tags()


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception) -> JSONResponse:  # pragma: no cover
    return JSONResponse(status_code=500, content={"detail": f"{type(exc).__name__}: {exc}"})
