"""GitHub App authentication and check runs (free developer app)."""

from __future__ import annotations

import asyncio
import re
import time
from urllib.parse import quote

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


_REPO_PART = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]*$")


def _valid_repo(repo: str) -> tuple[str, str] | None:
    parts = str(repo or "").strip().split("/")
    if len(parts) != 2:
        return None
    owner, name = parts
    if ".." in owner or ".." in name:
        return None
    if not _REPO_PART.match(owner) or not _REPO_PART.match(name):
        return None
    return owner, name


async def fetch_pull_request_files(
    repo: str, pr_number: int, *, token: str | None = None, max_pages: int = 3
) -> list[dict] | None:
    """Fetch per-file diffs for a PR. Returns None when no token is available.

    Uses the PAT-first repo_token() path (same as PR comments) so PAT-only
    setups still get code reviews; create_check_run stays App-only.
    """
    parsed = _valid_repo(repo)
    if parsed is None:
        return None
    owner, name = parsed
    token = token or await repo_token(repo)
    if not token:
        return None
    files: list[dict] = []
    async with httpx.AsyncClient(timeout=20.0) as client:
        for page in range(1, max(1, max_pages) + 1):
            url = (
                f"{API}/repos/{quote(owner, safe='')}/{quote(name, safe='')}"
                f"/pulls/{int(pr_number)}/files"
            )
            response = None
            for attempt in range(2):
                try:
                    response = await client.get(
                        url,
                        headers=_headers(token),
                        params={"per_page": 100, "page": page},
                    )
                except Exception:  # noqa: BLE001 - one bounded retry, then give up
                    response = None
                if response is not None and response.status_code < 500:
                    break
                if attempt == 0:
                    await asyncio.sleep(1.0)
            if response is None or response.status_code >= 400:
                return files or None
            batch = response.json()
            if not isinstance(batch, list) or not batch:
                break
            for item in batch:
                if not isinstance(item, dict):
                    continue
                files.append(
                    {
                        "filename": str(item.get("filename") or ""),
                        "status": str(item.get("status") or "modified"),
                        "patch": item.get("patch"),
                        "previous_filename": item.get("previous_filename"),
                    }
                )
            if len(batch) < 100:
                break
    return files
