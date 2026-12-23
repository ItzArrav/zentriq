from __future__ import annotations

import asyncio
import logging
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime

from sqlalchemy import func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from .config import get_settings
from .entitlements import workspace_is_unlimited
from .models import ApiKey, Base, Run, UsagePeriod, User, Workspace
from .security import generate_api_key, hash_api_key, key_prefix

log = logging.getLogger("zentriq.db")

_settings = get_settings()
engine = create_async_engine(_settings.database_url, pool_pre_ping=True, pool_size=10, max_overflow=20)
SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


@asynccontextmanager
async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session


def current_period() -> str:
    return datetime.now(UTC).strftime("%Y-%m")


async def init_db(retries: int = 30, delay: float = 2.0) -> None:
    """Create the schema, waiting briefly for Postgres after a host restart."""
    for attempt in range(1, retries + 1):
        try:
            async with engine.begin() as conn:
                await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
                await conn.run_sync(Base.metadata.create_all)
                # additive migrations for existing deployments
                await conn.execute(
                    text("ALTER TABLE runs ADD COLUMN IF NOT EXISTS product VARCHAR(16) DEFAULT 'web'")
                )
                await conn.execute(
                    text("ALTER TABLE runs ADD COLUMN IF NOT EXISTS config JSONB DEFAULT '{}'::jsonb")
                )
                await conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS password_hash VARCHAR(255)"))
                await conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS google_sub VARCHAR(64)"))
                await conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS github_id VARCHAR(64)"))
                await conn.execute(
                    text("ALTER TABLE users ADD COLUMN IF NOT EXISTS name VARCHAR(160) DEFAULT ''")
                )
                await conn.execute(
                    text("ALTER TABLE users ADD COLUMN IF NOT EXISTS picture VARCHAR(512) DEFAULT ''")
                )
                # One account per Google/GitHub identity; NULL rows stay allowed.
                await conn.execute(
                    text(
                        "CREATE UNIQUE INDEX IF NOT EXISTS ux_users_google_sub "
                        "ON users (google_sub) WHERE google_sub IS NOT NULL"
                    )
                )
                await conn.execute(
                    text(
                        "CREATE UNIQUE INDEX IF NOT EXISTS ux_users_github_id "
                        "ON users (github_id) WHERE github_id IS NOT NULL"
                    )
                )
                await conn.execute(
                    text("ALTER TABLE runs ADD COLUMN IF NOT EXISTS quota_refunded BOOLEAN DEFAULT FALSE")
                )
                await conn.execute(
                    text("ALTER TABLE workspaces ADD COLUMN IF NOT EXISTS settings JSONB DEFAULT '{}'::jsonb")
                )
                await conn.execute(
                    text(
                        "CREATE INDEX IF NOT EXISTS ix_rag_embedding ON rag_memories "
                        "USING hnsw (embedding vector_cosine_ops)"
                    )
                )
            return
        except Exception as exc:
            if attempt >= retries:
                raise
            log.warning("database not ready (attempt %s/%s): %s", attempt, retries, exc)
            await asyncio.sleep(delay)


def _slugify(name: str) -> str:
    base = "".join(c if c.isalnum() else "-" for c in name.lower()).strip("-")
    base = "-".join(filter(None, base.split("-"))) or "workspace"
    return f"{base[:120]}-{uuid.uuid4().hex[:6]}"


async def ensure_bootstrap() -> str:
    """Create the default workspace/user/API key on first boot. Returns the raw key."""
    settings = get_settings()
    async with get_session() as session:
        existing = await session.scalar(select(ApiKey).limit(1))

    raw_key = settings.zentriq_bootstrap_api_key.strip()
    if existing is not None:
        return raw_key  # already provisioned; env key is expected to be unchanged

    async with get_session() as session:
        ws = Workspace(
            name=settings.zentriq_bootstrap_workspace,
            slug=_slugify(settings.zentriq_bootstrap_workspace),
            plan="pro",
            monthly_audit_limit=settings.zentriq_default_monthly_audits,
        )
        session.add(ws)
        await session.flush()
        session.add(User(workspace_id=ws.id, email=settings.zentriq_bootstrap_email, role="owner"))
        session.add(
            ApiKey(
                workspace_id=ws.id,
                name="bootstrap",
                prefix=key_prefix(raw_key),
                key_hash=hash_api_key(raw_key),
            )
        )
        session.add(UsagePeriod(workspace_id=ws.id, period=current_period(), audits_used=0))
        await session.commit()
    return raw_key


async def provision_workspace(
    name: str, email: str, plan: str, monthly_limit: int
) -> tuple[Workspace, str]:
    raw_key = generate_api_key()
    async with get_session() as session:
        ws = Workspace(name=name, slug=_slugify(name), plan=plan, monthly_audit_limit=monthly_limit)
        session.add(ws)
        await session.flush()
        session.add(User(workspace_id=ws.id, email=email, role="owner"))
        session.add(
            ApiKey(workspace_id=ws.id, name="default", prefix=key_prefix(raw_key), key_hash=hash_api_key(raw_key))
        )
        session.add(UsagePeriod(workspace_id=ws.id, period=current_period(), audits_used=0))
        await session.commit()
        await session.refresh(ws)
    return ws, raw_key


async def find_account(email: str) -> tuple[User, Workspace] | None:
    async with get_session() as session:
        row = (
            await session.execute(
                select(User, Workspace).join(Workspace, User.workspace_id == Workspace.id).where(
                    User.email == email.strip().lower()
                )
            )
        ).first()
        if row is None:
            return None
        user, workspace = row
        session.expunge(user)
        session.expunge(workspace)
        return user, workspace


async def create_account(email: str, password_hash: str, org_name: str) -> tuple[Workspace, str]:
    raw_key = generate_api_key()
    async with get_session() as session:
        ws = Workspace(name=org_name, slug=_slugify(org_name), plan="trial", monthly_audit_limit=5)
        session.add(ws)
        await session.flush()
        session.add(
            User(workspace_id=ws.id, email=email.strip().lower(), role="owner", password_hash=password_hash)
        )
        session.add(
            ApiKey(workspace_id=ws.id, name="signup", prefix=key_prefix(raw_key), key_hash=hash_api_key(raw_key))
        )
        session.add(UsagePeriod(workspace_id=ws.id, period=current_period(), audits_used=0))
        await session.commit()
        await session.refresh(ws)
    return ws, raw_key


async def create_api_key(workspace_id) -> str:
    raw_key = generate_api_key()
    async with get_session() as session:
        session.add(
            ApiKey(workspace_id=workspace_id, name="login", prefix=key_prefix(raw_key), key_hash=hash_api_key(raw_key))
        )
        await session.commit()
    return raw_key


async def get_usage(session: AsyncSession, workspace_id: uuid.UUID) -> UsagePeriod:
    period = current_period()
    usage = await session.scalar(
        select(UsagePeriod).where(
            UsagePeriod.workspace_id == workspace_id, UsagePeriod.period == period
        )
    )
    if usage is None:
        usage = UsagePeriod(workspace_id=workspace_id, period=period, audits_used=0)
        session.add(usage)
        await session.flush()
    return usage


async def consume_audit_credit(session: AsyncSession, workspace: Workspace) -> UsagePeriod:
    """Atomically bump the monthly counter, raising when the plan quota is exhausted.

    The UPDATE already synchronises the ORM instance; incrementing it again here
    would make SQLAlchemy write the +1 twice (two credits per audit).
    """
    usage = await get_usage(session, workspace.id)
    if usage.audits_used >= workspace.monthly_audit_limit and not await workspace_is_unlimited(session, workspace.id):
        raise PermissionError(
            f"Monthly audit quota reached ({usage.audits_used}/{workspace.monthly_audit_limit}). "
            "Increase the workspace audit limit to continue."
        )
    await session.execute(
        update(UsagePeriod)
        .where(UsagePeriod.id == usage.id)
        .values(audits_used=UsagePeriod.audits_used + 1)
    )
    await session.flush()
    return usage


async def fail_stale_runs() -> int:
    """Runs owned by a previous process can never finish; mark them failed.

    Stale runs never produced a deliverable, so their audit credit is refunded
    (once) instead of silently burning the workspace quota.
    """
    async with get_session() as session:
        rows = (
            await session.execute(
                select(Run.id, Run.workspace_id, Run.plan, Run.quota_refunded).where(
                    Run.status.in_(("QUEUED", "RUNNING"))
                )
            )
        ).all()
        if not rows:
            return 0
        refunds: dict[uuid.UUID, int] = {}
        for run_id, workspace_id, plan, refunded in rows:
            if plan is None and not refunded:
                await session.execute(
                    update(Run).where(Run.id == run_id).values(quota_refunded=True)
                )
                refunds[workspace_id] = refunds.get(workspace_id, 0) + 1
        for workspace_id, count in refunds.items():
            await session.execute(
                update(UsagePeriod)
                .where(
                    UsagePeriod.workspace_id == workspace_id,
                    UsagePeriod.period == current_period(),
                )
                .values(audits_used=func.greatest(UsagePeriod.audits_used - count, 0))
            )
        await session.execute(
            update(Run)
            .where(Run.status.in_(("QUEUED", "RUNNING")))
            .values(status="FAILED", error="Interrupted by server restart; audit credit refunded")
        )
        await session.commit()
    return len(rows)
