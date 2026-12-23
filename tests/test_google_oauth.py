from __future__ import annotations

import time
from types import SimpleNamespace

import jwt as pyjwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from zentriq import google_oauth
from zentriq.config import get_settings
from zentriq.google_oauth import (
    GoogleAuthError,
    exchange_code,
    make_state,
    verify_id_token,
    verify_state,
)


def _settings(**overrides):
    settings = get_settings()
    defaults = {
        "google_client_id": "test-client-id",
        "google_client_secret": "test-client-secret",
        "zentriq_secret_key": "unit-test-secret",
        "public_base_url": "https://zentriq.test",
    }
    defaults.update(overrides)
    for key, value in defaults.items():
        setattr(settings, key, value)
    return settings


def test_configured_requires_both_credentials(monkeypatch):
    _settings(google_client_id="", google_client_secret="")
    assert google_oauth.configured() is False
    _settings()
    assert google_oauth.configured() is True


def test_redirect_uri_follows_public_base_url(monkeypatch):
    _settings(public_base_url="https://zentriq.test/")
    assert google_oauth.redirect_uri() == "https://zentriq.test/auth/google/callback"


def test_state_roundtrip_rejects_expired_and_tampered(monkeypatch):
    _settings()
    state = make_state()
    assert verify_state(state) is True
    # tamper with the nonce, keep the signature
    nonce, expires, sig = state.split("|")
    assert verify_state(f"evil|{expires}|{sig}") is False
    assert verify_state("garbage") is False
    assert verify_state("") is False
    # expired state (the shared helper lives in zentriq.security)
    from zentriq import security

    future = time.time() + 10_000
    monkeypatch.setattr(security.time, "time", lambda: future)
    assert verify_state(state) is False


def test_authorize_url_carries_scope_and_state(monkeypatch):
    _settings()
    url = google_oauth.authorize_url(make_state())
    assert url.startswith("https://accounts.google.com/o/oauth2/v2/auth")
    assert "scope=openid+email+profile" in url
    assert "redirect_uri=https%3A%2F%2Fzentriq.test%2Fauth%2Fgoogle%2Fcallback" in url
    assert "prompt=select_account" in url


@pytest.fixture()
def rsa_pair():
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    public_pem = key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return private_pem, public_pem


def _google_jwt(private_pem, **claims) -> str:
    now = int(time.time())
    payload = {
        "iss": "https://accounts.google.com",
        "aud": "test-client-id",
        "sub": "google-sub-123",
        "email": "arrav@example.com",
        "email_verified": True,
        "name": "Arrav Kumar",
        "picture": "https://lh3.googleusercontent.com/x",
        "iat": now,
        "exp": now + 600,
    }
    payload.update(claims)
    return pyjwt.encode(payload, private_pem, algorithm="RS256", headers={"kid": "test-kid"})


def _fake_jwk_client(monkeypatch, public_pem):
    monkeypatch.setattr(
        google_oauth, "_jwk_client", SimpleNamespace(get_signing_key_from_jwt=lambda _t: SimpleNamespace(key=public_pem))
    )


def test_verify_id_token_accepts_google_identity(monkeypatch, rsa_pair):
    _settings()
    private_pem, public_pem = rsa_pair
    _fake_jwk_client(monkeypatch, public_pem)
    claims = verify_id_token(_google_jwt(private_pem))
    assert claims["sub"] == "google-sub-123"
    assert claims["email"] == "arrav@example.com"


def test_verify_id_token_rejects_wrong_audience_issuer_and_unverified_email(monkeypatch, rsa_pair):
    _settings()
    private_pem, public_pem = rsa_pair
    _fake_jwk_client(monkeypatch, public_pem)
    with pytest.raises(GoogleAuthError):
        verify_id_token(_google_jwt(private_pem, aud="some-other-app"))
    with pytest.raises(GoogleAuthError):
        verify_id_token(_google_jwt(private_pem, iss="https://evil.example"))
    with pytest.raises(GoogleAuthError):
        verify_id_token(_google_jwt(private_pem, email_verified=False))
    with pytest.raises(GoogleAuthError):
        verify_id_token(_google_jwt(private_pem, email=""))


def test_verify_id_token_rejects_expired_token(monkeypatch, rsa_pair):
    _settings()
    private_pem, public_pem = rsa_pair
    _fake_jwk_client(monkeypatch, public_pem)
    with pytest.raises(GoogleAuthError):
        verify_id_token(_google_jwt(private_pem, exp=int(time.time()) - 60))


class _FakeResponse:
    def __init__(self, status_code: int, payload: dict) -> None:
        self.status_code = status_code
        self._payload = payload

    def json(self) -> dict:
        return self._payload


class _FakeClient:
    def __init__(self, *args, **kwargs) -> None:
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc) -> None:
        return None

    async def post(self, url, data=None) -> _FakeResponse:
        if self.fail:
            import httpx

            raise httpx.ConnectError("network down")
        return _FakeResponse(self.status, self.payload)

    status = 200
    payload = {"id_token": "abc.def.ghi", "access_token": "x"}
    fail = False


@pytest.mark.asyncio
async def test_exchange_code_returns_tokens(monkeypatch):
    _settings()
    monkeypatch.setattr(google_oauth.httpx, "AsyncClient", _FakeClient)
    tokens = await exchange_code("auth-code-123")
    assert tokens["id_token"] == "abc.def.ghi"


@pytest.mark.asyncio
async def test_exchange_code_maps_failures_to_safe_messages(monkeypatch):
    _settings()
    monkeypatch.setattr(google_oauth.httpx, "AsyncClient", _FakeClient)
    google_oauth._FakeClient = _FakeClient  # keep reference for mutation
    _FakeClient.status = 400
    with pytest.raises(GoogleAuthError):
        await exchange_code("bad-code")
    _FakeClient.status = 200
    _FakeClient.payload = {"access_token": "no-id-token"}
    with pytest.raises(GoogleAuthError):
        await exchange_code("bad-code")
    _FakeClient.payload = {"id_token": "abc.def.ghi"}
    _FakeClient.fail = True
    with pytest.raises(GoogleAuthError):
        await exchange_code("bad-code")
    _FakeClient.fail = False


@pytest.mark.asyncio
async def test_exchange_code_requires_configuration(monkeypatch):
    _settings(google_client_secret="")
    with pytest.raises(GoogleAuthError):
        await exchange_code("any")
