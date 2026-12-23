"""GitHub App authentication and check runs (free developer app)."""

from __future__ import annotations

import time

import httpx
import jwt

from .config import get_settings

API = "https://api.github.com"


def configured() -> bool:
    settings = get_settings()
    return bool(settings.github_app_id and settings.github_app_private_key)


def _private_key() -> str:
    return get_settings().github_app_private_key.replace("\\n", "\n").strip()


def app_jwt() -> str:
    settings = get_settings()
    now = int(time.time())
    return jwt.encode(
        {"iat": now - 60, "exp": now + 540, "iss": settings.github_app_id},
        _private_key(),
        algorithm="RS256",
    )


def _headers(token: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


async def installation_token(repo: str) -> str | None:
    """Exchange the App JWT for a short-lived installation token for `owner/repo`."""
    if not configured():
        return None
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.get(f"{API}/repos/{repo}/installation", headers=_headers(app_jwt()))
        if response.status_code >= 400:
            return None
        installation_id = response.json().get("id")
        if not installation_id:
            return None
        token_response = await client.post(
            f"{API}/app/installations/{installation_id}/access_tokens",
            headers=_headers(app_jwt()),
        )
        if token_response.status_code >= 400:
            return None
        return token_response.json().get("token")


async def repo_token(repo: str) -> str | None:
    """Return a PAT when configured, otherwise a short-lived App installation token."""
    token = get_settings().github_token.strip()
    if token:
        return token
    return await installation_token(repo)


async def create_check_run(
    *,
    repo: str,
    head_sha: str,
    conclusion: str,
    title: str,
    summary: str,
    details_url: str | None = None,
) -> dict | None:
    token = await installation_token(repo)
    if not token or not head_sha:
        return None
    payload: dict = {
        "name": "Zentriq QA audit",
        "head_sha": head_sha,
        "status": "completed",
        "conclusion": conclusion,
        "output": {"title": title[:255], "summary": summary[:65000]},
    }
    if details_url:
        payload["details_url"] = details_url
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.post(
            f"{API}/repos/{repo}/check-runs", headers=_headers(token), json=payload
        )
        if response.status_code >= 400:
            return None
        return response.json()
