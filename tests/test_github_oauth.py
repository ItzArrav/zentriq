from __future__ import annotations

import pytest

from zentriq import github_oauth
from zentriq.config import get_settings
from zentriq.github_oauth import (
    GitHubAuthError,
    exchange_code,
    fetch_identity,
)


def _settings(**overrides):
    settings = get_settings()
    defaults = {
        "github_oauth_client_id": "github-client-id",
        "github_oauth_client_secret": "github-client-secret",
        "zentriq_secret_key": "unit-test-secret",
        "public_base_url": "https://zentriq.test",
    }
    defaults.update(overrides)
    for key, value in defaults.items():
        setattr(settings, key, value)
    return settings


def test_configured_requires_both_credentials():
    _settings(github_oauth_client_secret="")
    assert github_oauth.configured() is False
    _settings()
    assert github_oauth.configured() is True


def test_state_roundtrip_and_authorize_url():
    _settings()
    state = github_oauth.make_state()
    assert github_oauth.verify_state(state) is True
    assert github_oauth.verify_state("tampered") is False
    url = github_oauth.authorize_url(state)
    assert url.startswith("https://github.com/login/oauth/authorize")
    assert "client_id=github-client-id" in url
    assert "scope=read%3Auser+user%3Aemail" in url
    assert "redirect_uri=https%3A%2F%2Fzentriq.test%2Fauth%2Fgithub%2Fcallback" in url


class _FakeResponse:
    def __init__(self, status_code: int, payload) -> None:
        self.status_code = status_code
        self._payload = payload

    def json(self):
        if isinstance(self._payload, Exception):
            raise self._payload
        return self._payload


class _FakeClient:
    """Routes GET/POST by URL substring; configured per-test via class attrs."""

    token_status = 200
    token_payload = {"access_token": "gho_token_123", "token_type": "bearer"}
    user_payload = {"id": 98765, "login": "arrav", "name": "Arrav Kumar", "avatar_url": "https://avatars.example/u"}
    emails_payload = [{"email": "arrav@example.com", "primary": True, "verified": True}]
    fail_on = ""

    def __init__(self, *args, **kwargs) -> None:
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc) -> None:
        return None

    async def post(self, url, data=None, headers=None) -> _FakeResponse:
        if "access_token" in url or "login/oauth" in url:
            if "network" in self.fail_on:
                import httpx

                raise httpx.ConnectError("down")
            return _FakeResponse(self.token_status, self.token_payload)
        raise AssertionError(f"unexpected POST {url}")

    async def get(self, url, headers=None) -> _FakeResponse:
        if "network" in self.fail_on:
            import httpx

            raise httpx.ConnectError("down")
        if url.endswith("/user"):
            return _FakeResponse(200, self.user_payload)
        if url.endswith("/user/emails"):
            return _FakeResponse(200, self.emails_payload)
        raise AssertionError(f"unexpected GET {url}")


@pytest.mark.asyncio
async def test_exchange_code_returns_token(monkeypatch):
    _settings()
    monkeypatch.setattr(github_oauth.httpx, "AsyncClient", _FakeClient)
    assert await exchange_code("code-123") == "gho_token_123"


@pytest.mark.asyncio
async def test_exchange_code_maps_rejections_to_safe_messages(monkeypatch):
    _settings()
    monkeypatch.setattr(github_oauth.httpx, "AsyncClient", _FakeClient)
    _FakeClient.token_status = 404
    with pytest.raises(GitHubAuthError):
        await exchange_code("bad")
    _FakeClient.token_status = 200
    _FakeClient.token_payload = {"error": "bad_verification_code"}
    with pytest.raises(GitHubAuthError):
        await exchange_code("bad")
    _FakeClient.token_payload = {"access_token": "gho_token_123"}
    _FakeClient.fail_on = "network"
    with pytest.raises(GitHubAuthError):
        await exchange_code("bad")
    _FakeClient.fail_on = ""


@pytest.mark.asyncio
async def test_fetch_identity_prefers_primary_verified_email(monkeypatch):
    _settings()
    monkeypatch.setattr(github_oauth.httpx, "AsyncClient", _FakeClient)
    claims = await fetch_identity("gho_token_123")
    assert claims["github_id"] == "98765"
    assert claims["login"] == "arrav"
    assert claims["email"] == "arrav@example.com"
    assert claims["name"] == "Arrav Kumar"


@pytest.mark.asyncio
async def test_fetch_identity_rejects_accounts_without_verified_email(monkeypatch):
    _settings()
    monkeypatch.setattr(github_oauth.httpx, "AsyncClient", _FakeClient)
    _FakeClient.emails_payload = [
        {"email": "unverified@example.com", "primary": True, "verified": False},
    ]
    with pytest.raises(GitHubAuthError):
        await fetch_identity("gho_token_123")
    # verified but non-primary is still accepted
    _FakeClient.emails_payload = [
        {"email": "private@example.com", "primary": False, "verified": True},
        {"email": "public@example.com", "primary": True, "verified": False},
    ]
    claims = await fetch_identity("gho_token_123")
    assert claims["email"] == "private@example.com"


@pytest.mark.asyncio
async def test_exchange_code_requires_configuration(monkeypatch):
    _settings(github_oauth_client_secret="")
    with pytest.raises(GitHubAuthError):
        await exchange_code("any")
