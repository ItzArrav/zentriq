"""GitHub Sign-In: OAuth web flow with a verified primary email.

Mirrors the Google flow: authorize with a signed CSRF state, exchange the code
server-side, read the GitHub identity (requiring a verified email from the
user:email scope) and issue the same one-time connect token the console
exchanges for a workspace API key. A GitHub identity whose verified email
matches an existing account links to it instead of creating a duplicate.
"""

from __future__ import annotations

import logging
from typing import Any
from urllib.parse import urlencode

import httpx
from sqlalchemy import select

from .config import get_settings
from .db import _slugify, current_period, get_session
from .models import ApiKey, UsagePeriod, User, Workspace
from .security import (
    generate_api_key,
    hash_api_key,
    key_prefix,
    sign_oauth_state,
    verify_oauth_state,
)

log = logging.getLogger("zentriq.github")

GITHUB_AUTH_URL = "https://github.com/login/oauth/authorize"
GITHUB_TOKEN_URL = "https://github.com/login/oauth/access_token"
GITHUB_API = "https://api.github.com"
SCOPES = "read:user user:email"
STATE_TTL_SEC = 600.0
HTTP_TIMEOUT = 15.0
API_HEADERS = {"Accept": "application/vnd.github+json", "User-Agent": "zentriq"}


class GitHubAuthError(RuntimeError):
    """Raised with a user-safe message when the flow cannot complete."""


def configured() -> bool:
    settings = get_settings()
    return bool(settings.github_oauth_client_id.strip() and settings.github_oauth_client_secret.strip())


def redirect_uri() -> str:
    return get_settings().public_base_url.rstrip("/") + "/auth/github/callback"


def make_state() -> str:
    return sign_oauth_state(get_settings().zentriq_secret_key, STATE_TTL_SEC)


def verify_state(state: str) -> bool:
    return verify_oauth_state(state, get_settings().zentriq_secret_key)


def authorize_url(state: str) -> str:
    settings = get_settings()
    params = urlencode(
        {
            "client_id": settings.github_oauth_client_id,
            "redirect_uri": redirect_uri(),
            "scope": SCOPES,
            "state": state,
        }
    )
    return f"{GITHUB_AUTH_URL}?{params}"


async def exchange_code(code: str) -> str:
    settings = get_settings()
    if not configured():
        raise GitHubAuthError("GitHub sign-in is not configured on this deployment")
    data = {
        "client_id": settings.github_oauth_client_id,
        "client_secret": settings.github_oauth_client_secret,
        "code": code,
        "redirect_uri": redirect_uri(),
    }
    try:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
            response = await client.post(
                GITHUB_TOKEN_URL, data=data, headers={**API_HEADERS, "Accept": "application/json"}
            )
    except httpx.HTTPError as exc:
        log.warning("GitHub token exchange failed: %s", exc)
        raise GitHubAuthError("GitHub sign-in could not be completed. Try again.") from exc
    if response.status_code != 200:
        log.warning("GitHub token exchange HTTP %s", response.status_code)
        raise GitHubAuthError("GitHub rejected the sign-in code. Start again.")
    tokens = response.json()
    if tokens.get("error") or not tokens.get("access_token"):
        log.warning("GitHub token exchange error: %s", tokens.get("error"))
        raise GitHubAuthError("GitHub rejected the sign-in code. Start again.")
    return str(tokens["access_token"])


async def fetch_identity(access_token: str) -> dict[str, Any]:
    """Read the GitHub profile and require a verified email (user:email scope)."""
    headers = {**API_HEADERS, "Authorization": f"Bearer {access_token}"}
    try:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
            user_response = await client.get(f"{GITHUB_API}/user", headers=headers)
            if user_response.status_code != 200:
                raise GitHubAuthError("GitHub did not return your profile. Try again.")
            profile = user_response.json()
            emails_response = await client.get(f"{GITHUB_API}/user/emails", headers=headers)
            emails = emails_response.json() if emails_response.status_code == 200 else []
    except GitHubAuthError:
        raise
    except httpx.HTTPError as exc:
        log.warning("GitHub identity fetch failed: %s", exc)
        raise GitHubAuthError("GitHub sign-in could not be completed. Try again.") from exc

    verified = [e for e in emails if isinstance(e, dict) and e.get("verified") and e.get("email")]
    if not verified:
        raise GitHubAuthError(
            "Your GitHub account has no verified email. Add one at github.com/settings/emails and retry."
        )
    primary = [e for e in verified if e.get("primary")] or verified
    return {
        "github_id": str(profile.get("id") or ""),
        "login": str(profile.get("login") or ""),
        "name": str(profile.get("name") or "").strip(),
        "picture": str(profile.get("avatar_url") or ""),
        "email": str(primary[0]["email"]).strip().lower(),
    }


async def upsert_github_user(claims: dict[str, Any]) -> tuple[Workspace, str, bool]:
    """Match a GitHub identity to an account. Returns (workspace, key, created).

    Order: github_id -> verified email (link) -> provision a trial workspace.
    """
    github_id = claims["github_id"]
    if not github_id:
        raise GitHubAuthError("GitHub did not return a stable account id.")
    email = claims["email"]
    name = claims["name"] or claims["login"]
    picture = claims["picture"]

    async with get_session() as session:
        user = await session.scalar(select(User).where(User.github_id == github_id))
        if user is None:
            user = await session.scalar(select(User).where(User.email == email))
            if user is not None:
                # GitHub verified this email, so the identity links to the account
                # that already owns it. Password and other providers stay usable.
                user.github_id = github_id
        if user is not None:
            user.name = name or user.name
            user.picture = picture or user.picture
            workspace = await session.get(Workspace, user.workspace_id)
            await session.commit()
            if workspace is None:
                raise GitHubAuthError("Workspace for this account no longer exists.")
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
                github_id=github_id,
                name=name,
                picture=picture,
            )
        )
        raw_key = generate_api_key()
        session.add(
            ApiKey(
                workspace_id=workspace.id,
                name="github",
                prefix=key_prefix(raw_key),
                key_hash=hash_api_key(raw_key),
            )
        )
        session.add(UsagePeriod(workspace_id=workspace.id, period=current_period(), audits_used=0))
        await session.commit()
        return workspace, raw_key, True
