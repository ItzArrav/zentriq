"""Auth, password reset and API-key HTTP contracts."""

from __future__ import annotations

from urllib.parse import parse_qs, urlparse

import pytest

import zentriq.api as api

pytestmark = pytest.mark.api


async def test_signup_login_and_me(client, seeded):
    r = await client.post(
        "/api/v1/auth/signup",
        json={"email": "new@alpha.test", "password": "long-enough-pass", "org_name": "New Co"},
    )
    assert r.status_code == 201
    key = r.json()["api_key"]
    assert key.startswith("zq_")
    assert r.json()["workspace"]["name"] == "New Co"

    dup = await client.post(
        "/api/v1/auth/signup",
        json={"email": "NEW@alpha.test", "password": "long-enough-pass", "org_name": "New Co"},
    )
    assert dup.status_code == 409

    bad = await client.post(
        "/api/v1/auth/signup",
        json={"email": "not-an-email", "password": "short", "org_name": "X"},
    )
    assert bad.status_code == 422

    wrong = await client.post(
        "/api/v1/auth/login", json={"email": "owner@alpha.test", "password": "wrong-password"}
    )
    assert wrong.status_code == 401

    ok = await client.post(
        "/api/v1/auth/login", json={"email": "OWNER@alpha.test", "password": "alpha-secret-123"}
    )
    assert ok.status_code == 200
    assert ok.json()["email"] == "owner@alpha.test"
    assert ok.json()["workspace"]["id"] == seeded["alpha"]["id"]

    me = await client.get("/api/v1/me", headers={"X-API-Key": ok.json()["api_key"]})
    assert me.status_code == 200
    assert me.json()["workspace"]["id"] == seeded["alpha"]["id"]


async def test_api_key_forms_revocation_and_cross_workspace(client, seeded):
    assert (await client.get("/api/v1/me")).status_code == 401
    assert (await client.get("/api/v1/me", headers={"X-API-Key": "zq_bogus"})).status_code == 401

    bearer = {"Authorization": f"Bearer {seeded['alpha']['key']}"}
    assert (await client.get("/api/v1/me", headers=bearer)).status_code == 200

    created = await client.post("/api/v1/api-keys?name=ci", headers=seeded["alpha"]["headers"])
    assert created.status_code == 201
    extra_key = created.json()["api_key"]
    assert created.json()["prefix"] == extra_key[:12]
    assert (await client.get("/api/v1/me", headers={"X-API-Key": extra_key})).status_code == 200

    listed = await client.get("/api/v1/api-keys", headers=seeded["alpha"]["headers"])
    assert listed.status_code == 200
    ids = {row["id"]: row for row in listed.json()["keys"]}
    assert len(ids) == 2
    extra_id = next(k for k, v in ids.items() if v["name"] == "ci")

    # Another workspace cannot revoke a key it does not own.
    denied = await client.delete(
        f"/api/v1/api-keys/{extra_id}", headers=seeded["beta"]["headers"]
    )
    assert denied.status_code == 404

    revoke = await client.delete(f"/api/v1/api-keys/{extra_id}", headers=seeded["alpha"]["headers"])
    assert revoke.status_code == 204
    assert (await client.get("/api/v1/me", headers={"X-API-Key": extra_key})).status_code == 401
    assert (await client.get("/api/v1/me", headers=seeded["alpha"]["headers"])).status_code == 200


async def test_password_reset_is_generic_and_single_use(client, seeded, reset_emails):
    existing = {
        "email": "owner@alpha.test",
        "password": "brand-new-password",
        "org_name": "Alpha QA",
    }
    r1 = await client.post(
        "/api/v1/auth/password-reset/request", json={"email": "owner@alpha.test"}
    )
    r2 = await client.post(
        "/api/v1/auth/password-reset/request", json={"email": "nobody@alpha.test"}
    )
    assert r1.status_code == r2.status_code == 200
    assert r1.json() == r2.json()
    assert len(reset_emails) == 1
    token = parse_qs(urlparse(reset_emails[0]).query)["token"][0]
    assert len(token) >= 20

    confirm = await client.post(
        "/api/v1/auth/password-reset/confirm", json={"token": token, "password": existing["password"]}
    )
    assert confirm.status_code == 200
    replay = await client.post(
        "/api/v1/auth/password-reset/confirm", json={"token": token, "password": "another-password"}
    )
    assert replay.status_code == 400

    assert (
        await client.post(
            "/api/v1/auth/login", json={"email": "owner@alpha.test", "password": "alpha-secret-123"}
        )
    ).status_code == 401
    assert (
        await client.post(
            "/api/v1/auth/login", json={"email": "owner@alpha.test", "password": existing["password"]}
        )
    ).status_code == 200


async def test_auth_providers_truthful_state_and_unconfigured_redirects(client, monkeypatch):
    monkeypatch.setattr(api.google_oauth, "configured", lambda: False)
    monkeypatch.setattr(api.github_oauth, "configured", lambda: False)
    r = await client.get("/api/v1/auth/providers")
    assert r.status_code == 200
    assert r.json() == {"google": False, "github": False}

    for path in ("/auth/google", "/auth/github"):
        redirect = await client.get(path, follow_redirects=False)
        assert redirect.status_code == 307
        assert redirect.headers["location"].startswith("/login?oauth_error=")


@pytest.mark.parametrize("path", ["/api/v1/auth/google/exchange", "/api/v1/auth/connect/exchange"])
async def test_connect_token_exchange_single_use(client, path):
    token = api._stash_connect_token(
        {"workspace_id": "abc", "workspace_name": "Alpha QA", "api_key": "zq_exchange_demo"}
    )
    first = await client.post(path, json={"token": token})
    assert first.status_code == 200
    assert first.json()["api_key"] == "zq_exchange_demo"
    second = await client.post(path, json={"token": token})
    assert second.status_code == 401
