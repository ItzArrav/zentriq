"""Google Sign-In: OAuth 2.0 authorization code flow with verified id_tokens.

The web console stores a workspace API key, so the flow ends with a one-time
connect token that the frontend exchanges for a freshly minted key - the same
shape the email/password login already returns. Email/password accounts stay
fully usable; a Google identity with a verified email simply links to the
existing user instead of creating a duplicate.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import secrets
import time
from typing import Any
from urllib.parse import urlencode

import httpx
import jwt
from jwt import PyJWKClient
from sqlalchemy import select

from .config import get_settings
from .db import _slugify, current_period, get_session
from .models import ApiKey, UsagePeriod, User, Workspace
from .security import generate_api_key, hash_api_key, key_prefix

log = logging.getLogger("zentriq.google")

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_JWKS_URL = "https://www.googleapis.com/oauth2/v3/certs"
VALID_ISSUERS = ("accounts.google.com", "https://accounts.google.com")
STATE_TTL_SEC = 600.0
TOKEN_TIMEOUT = 15.0

_jwk_client = PyJWKClient(GOOGLE_JWKS_URL, cache_keys=True, lifespan=86400)


class GoogleAuthError(RuntimeError):
    """Raised with a user-safe message when the flow cannot complete."""


def configured() -> bool:
    settings = get_settings()
    return bool(settings.google_client_id.strip() and settings.google_client_secret.strip())


def redirect_uri() -> str:
    return get_settings().public_base_url.rstrip("/") + "/auth/google/callback"


def make_state() -> str:
    """HMAC-signed CSRF state: nonce + expiry, verifiable without server storage."""
    nonce = secrets.token_urlsafe(18)
    expires = int(time.time() + STATE_TTL_SEC)
    payload = f"{nonce}|{expires}"
    signature = hmac.new(
        get_settings().zentriq_secret_key.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    return f"{payload}|{signature}"


def verify_state(state: str) -> bool:
    try:
        nonce, expires, signature = (state or "").split("|")
        if int(expires) < time.time():
            return False
        expected = hmac.new(
            get_settings().zentriq_secret_key.encode("utf-8"),
            f"{nonce}|{expires}".encode(),
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(expected, signature.strip())
    except (ValueError, TypeError):
        return False


def authorize_url(state: str) -> str:
    settings = get_settings()
    params = urlencode(
        {
            "client_id": settings.google_client_id,
            "redirect_uri": redirect_uri(),
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "prompt": "select_account",
        }
    )
    return f"{GOOGLE_AUTH_URL}?{params}"


async def exchange_code(code: str) -> dict[str, Any]:
    settings = get_settings()
    if not configured():
        raise GoogleAuthError("Google sign-in is not configured on this deployment")
    data = {
        "code": code,
        "client_id": settings.google_client_id,
        "client_secret": settings.google_client_secret,
        "redirect_uri": redirect_uri(),
        "grant_type": "authorization_code",
    }
    try:
        async with httpx.AsyncClient(timeout=TOKEN_TIMEOUT) as client:
            response = await client.post(GOOGLE_TOKEN_URL, data=data)
    except httpx.HTTPError as exc:
        log.warning("Google token exchange failed: %s", exc)
        raise GoogleAuthError("Google sign-in could not be completed. Try again.") from exc
    if response.status_code != 200:
        log.warning("Google token exchange HTTP %s", response.status_code)
        raise GoogleAuthError("Google rejected the sign-in code. Start again.")
    tokens = response.json()
    if not tokens.get("id_token"):
        raise GoogleAuthError("Google did not return an identity token.")
    return tokens


def verify_id_token(id_token: str) -> dict[str, Any]:
    """Verify Google's id_token signature against its JWKS and enforce aud/iss/exp."""
    client_id = get_settings().google_client_id
    try:
        signing_key = _jwk_client.get_signing_key_from_jwt(id_token)
        claims = jwt.decode(
            id_token,
            signing_key.key,
            audience=client_id,
            algorithms=["RS256"],
            options={"verify_iss": False},
        )
    except jwt.PyJWTError as exc:
        log.warning("Google id_token rejected: %s", exc)
        raise GoogleAuthError("Google identity could not be verified. Try again.") from exc
    if claims.get("iss") not in VALID_ISSUERS:
        raise GoogleAuthError("Google identity came from an unexpected issuer.")
    if not claims.get("sub"):
        raise GoogleAuthError("Google identity is missing its subject id.")
    if not claims.get("email"):
        raise GoogleAuthError("Your Google account did not share an email address.")
    if not claims.get("email_verified"):
        raise GoogleAuthError("Your Google email is not verified. Verify it at google.com and retry.")
    return claims


async def upsert_google_user(claims: dict[str, Any]) -> tuple[Workspace, str, bool]:
    """Match a verified Google identity to an account. Returns (workspace, key, created).

    Order: google_sub -> verified email (link) -> provision a trial workspace.
    """
    sub = str(claims["sub"])
    email = str(claims["email"]).strip().lower()
    name = str(claims.get("name") or "").strip()[:160]
    picture = str(claims.get("picture") or "").strip()[:512]

    async with get_session() as session:
        user = await session.scalar(select(User).where(User.google_sub == sub))
        if user is None:
            user = await session.scalar(select(User).where(User.email == email))
            if user is not None:
                # Google verified this email, so the identity links to the account
                # that already owns it. The password stays usable.
                user.google_sub = sub
        if user is not None:
            user.name = name or user.name
            user.picture = picture or user.picture
            workspace = await session.get(Workspace, user.workspace_id)
            await session.commit()
            if workspace is None:
                raise GoogleAuthError("Workspace for this account no longer exists.")
            from .db import create_api_key as mint

            return workspace, await mint(workspace.id), False

        workspace = Workspace(
            name=f"{name.split()[0]}'s workspace" if name else f"{email.split('@')[0]}'s workspace",
            slug=_slugify(f"{email.split('@')[0]}-workspace"),
            plan="trial",
            monthly_audit_limit=5,
        )
        session.add(workspace)
        await session.flush()
        session.add(
            User(
                workspace_id=workspace.id,
                email=email,
                role="owner",
                google_sub=sub,
                name=name,
                picture=picture,
            )
        )
        raw_key = generate_api_key()
        session.add(
            ApiKey(
                workspace_id=workspace.id,
                name="google",
                prefix=key_prefix(raw_key),
                key_hash=hash_api_key(raw_key),
            )
        )
        session.add(UsagePeriod(workspace_id=workspace.id, period=current_period(), audits_used=0))
        await session.commit()
        return workspace, raw_key, True
