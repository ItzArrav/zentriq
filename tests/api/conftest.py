"""HTTP-level API tests: isolated Postgres, ASGI transport, no external calls."""

from __future__ import annotations

import os
import uuid
from collections.abc import AsyncIterator, Callable
from typing import Any

import httpx
import pytest
from sqlalchemy import text

import zentriq.api as api
from zentriq import db
from zentriq.models import ApiKey, Base, Run, User, Workspace
from zentriq.ratelimit import rate_limiter
from zentriq.security import generate_api_key, hash_api_key, hash_password, key_prefix
from zentriq.share import new_share_record

ADMIN_TOKEN = os.environ["ZENTRIQ_ADMIN_TOKEN"]


@pytest.fixture(autouse=True)
async def schema() -> AsyncIterator[None]:
    await db.init_db(retries=1, delay=0)
    yield


@pytest.fixture(autouse=True)
async def clean_db(schema: None) -> AsyncIterator[None]:
    """Reset in-memory limiters/caches and truncate every table between tests."""
    api._auth_hits.clear()
    api._unlimited_key_cache.clear()
    api._oauth_connect.clear()
    await rate_limiter.reset()
    async with db.engine.begin() as conn:
        tables = ", ".join(table.name for table in Base.metadata.sorted_tables)
        await conn.execute(text(f"TRUNCATE TABLE {tables} RESTART IDENTITY CASCADE"))
    yield
    # Release pooled asyncpg connections before pytest-asyncio closes this test's loop.
    await db.engine.dispose()


@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    # ASGITransport does not run the app lifespan: no run queue, no MCP session manager.
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=api.app), base_url="http://testserver"
    ) as http:
        yield http


@pytest.fixture
def reset_emails(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Capture password-reset URLs instead of talking to SMTP."""
    urls: list[str] = []

    def _capture(to_email: str, reset_url: str) -> None:
        urls.append(reset_url)

    monkeypatch.setattr(api, "_send_reset_email_sync", _capture)
    return urls


@pytest.fixture
def enqueued_runs(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Prevent queued audits from spawning real Playwright/LLM work."""
    ids: list[str] = []

    async def _enqueue(run_id: str) -> None:
        ids.append(str(run_id))

    monkeypatch.setattr(api.run_queue, "enqueue", _enqueue)
    return ids


@pytest.fixture
async def seeded() -> dict[str, dict[str, Any]]:
    """Two independent workspaces with owner credentials and API keys."""
    alpha_key = generate_api_key()
    beta_key = generate_api_key()
    async with db.get_session() as session:
        alpha = Workspace(name="Alpha QA", slug="alpha-qa", plan="pro", monthly_audit_limit=30)
        beta = Workspace(name="Beta QA", slug="beta-qa", plan="trial", monthly_audit_limit=5)
        session.add_all([alpha, beta])
        await session.flush()
        session.add_all(
            [
                User(
                    workspace_id=alpha.id,
                    email="owner@alpha.test",
                    password_hash=hash_password("alpha-secret-123"),
                    role="owner",
                ),
                User(
                    workspace_id=beta.id,
                    email="owner@beta.test",
                    password_hash=hash_password("beta-secret-123"),
                    role="owner",
                ),
                ApiKey(
                    workspace_id=alpha.id,
                    name="primary",
                    prefix=key_prefix(alpha_key),
                    key_hash=hash_api_key(alpha_key),
                ),
                ApiKey(
                    workspace_id=beta.id,
                    name="primary",
                    prefix=key_prefix(beta_key),
                    key_hash=hash_api_key(beta_key),
                ),
            ]
        )
        await session.commit()
        alpha_id, beta_id = str(alpha.id), str(beta.id)
    return {
        "alpha": {"id": alpha_id, "key": alpha_key, "headers": {"X-API-Key": alpha_key}},
        "beta": {"id": beta_id, "key": beta_key, "headers": {"X-API-Key": beta_key}},
    }


@pytest.fixture
def make_run(seeded: dict[str, dict[str, Any]]) -> Callable[..., Any]:
    """Insert a synthetic completed run directly into the test DB."""

    async def _make_run(
        workspace: str = "alpha",
        *,
        url: str = "https://app.example.com/login",
        status: str = "COMPLETE",
        plan: dict | None = None,
        stats: dict | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        run = Run(
            workspace_id=uuid.UUID(seeded[workspace]["id"]),
            url=url,
            product=kwargs.pop("product", "web"),
            status=status,
            plan=plan,
            stats=stats or {},
            **kwargs,
        )
        async with db.get_session() as session:
            session.add(run)
            await session.commit()
            await session.refresh(run)
        return {
            "id": str(run.id),
            "workspace": seeded[workspace],
            "url": url,
            "plan": plan,
            "stats": stats or {},
        }

    return _make_run


@pytest.fixture
def make_share(make_run: Callable[..., Any]) -> Callable[..., Any]:
    """Create a run with an active share link and return its raw token."""

    async def _make_share(*, expires_days: int = 30, **kwargs: Any) -> dict[str, Any]:
        token, record = new_share_record(expires_days)
        kwargs["stats"] = {**(kwargs.get("stats") or {}), "share": record}
        run = await make_run(**kwargs)
        run["share_token"] = token
        return run

    return _make_share
