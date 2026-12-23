"""Account-level entitlements that are safe to grant without weakening security."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .config import get_settings
from .models import User


def unlimited_emails() -> set[str]:
    """Emails listed in ZENTRIQ_UNLIMITED_EMAILS get unlimited audit quota."""
    raw = str(getattr(get_settings(), "zentriq_unlimited_emails", "") or "")
    return {part.strip().lower() for part in raw.split(",") if part.strip()}


def is_unlimited_email(email: str | None) -> bool:
    return bool(email) and email.strip().lower() in unlimited_emails()


async def workspace_is_unlimited(session: AsyncSession, workspace_id: uuid.UUID) -> bool:
    """True when a member account of the workspace is on the unlimited list."""
    emails = unlimited_emails()
    if not emails:
        return False
    found = await session.scalar(
        select(User.id)
        .where(User.workspace_id == workspace_id, func.lower(User.email).in_(sorted(emails)))
        .limit(1)
    )
    return found is not None
