"""Public share-link tokens for runs.

A share token is stored on the run as ``stats["share"]`` with only its
SHA-256 hash kept server-side. Revoking a share deletes that entry, which
invalidates every link minted from it immediately.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta

SHARE_PREFIX = "zq_share_"
DEFAULT_SHARE_DAYS = 30
MAX_SHARE_DAYS = 365


def generate_share_token() -> str:
    return SHARE_PREFIX + secrets.token_urlsafe(32)


def hash_share_token(raw: str) -> str:
    return hashlib.sha256((raw or "").strip().encode("utf-8")).hexdigest()


def new_share_record(days: int | None = None) -> tuple[str, dict]:
    """Return (raw_token, storable record) for a fresh share link."""
    span = DEFAULT_SHARE_DAYS if days is None else max(1, min(int(days), MAX_SHARE_DAYS))
    now = datetime.now(UTC)
    record = {
        "token_hash": "",
        "created_at": now.isoformat(),
        "expires_at": (now + timedelta(days=span)).isoformat(),
    }
    token = generate_share_token()
    record["token_hash"] = hash_share_token(token)
    return token, record


def _parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed


def share_is_valid(record: dict | None, raw_token: str, now: datetime | None = None) -> bool:
    """True only when the record exists, is unexpired, and the hash matches."""
    if not record or not raw_token:
        return False
    expected = str(record.get("token_hash") or "")
    if not expected:
        return False
    expires = _parse_iso(record.get("expires_at"))
    if expires is None:
        return False
    moment = now or datetime.now(UTC)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    if moment >= expires:
        return False
    return hmac.compare_digest(hash_share_token(raw_token), expected)
