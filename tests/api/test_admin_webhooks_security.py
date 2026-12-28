"""Admin endpoints, inbound webhooks, rate limiting and HTTP security headers."""

from __future__ import annotations

import os

import pytest

import zentriq.api as api
from zentriq import db
from zentriq.models import Run

ADMIN_TOKEN = os.environ["ZENTRIQ_ADMIN_TOKEN"]

pytestmark = pytest.mark.api


async def test_admin_token_gate_and_overview(client, seeded, make_run):
    h = {"X-Admin-Token": ADMIN_TOKEN}
    assert (await client.get("/api/v1/admin/overview")).status_code == 401
    assert (await client.get("/api/v1/admin/overview", headers={"X-Admin-Token": "wrong"})).status_code == 401
    overview = await client.get("/api/v1/admin/overview", headers=h)
    assert overview.status_code == 200
    assert overview.json()["totals"]["workspaces"] == 2
    assert "config" in overview.json()

    for path in ("/api/v1/admin/stats", "/api/v1/admin/users", "/api/v1/admin/runs"):
        assert (await client.get(path)).status_code == 401
        assert (await client.get(path, headers=h)).status_code == 200

    run = await make_run()
    assert (await client.get(f"/api/v1/runs/{run['id']}/audit", headers=seeded["alpha"]["headers"])).status_code == 404


async def test_admin_workspace_mutations_and_retention(client, seeded):
    h = {"X-Admin-Token": ADMIN_TOKEN}
    ws_id = seeded["alpha"]["id"]
    patched = await client.patch(
        f"/api/v1/admin/workspaces/{ws_id}",
        json={"plan": "agency", "add_audits": 10, "reset_usage": True},
        headers=h,
    )
    assert patched.status_code == 200
    assert patched.json()["plan"] == "agency"
    assert patched.json()["limit"] == 1010
    assert patched.json()["used"] == 0

    quota = await client.post(
        f"/api/v1/admin/workspaces/{ws_id}/quota",
        json={"monthly_audit_limit": 12},
        headers=h,
    )
    assert quota.status_code == 200
    assert quota.json()["monthly_audit_limit"] == 12

    users = await client.get(f"/api/v1/admin/workspaces/{ws_id}/users", headers=h)
    assert users.status_code == 200
    assert len(users.json()["users"]) == 1

    added = await client.post(
        f"/api/v1/admin/workspaces/{ws_id}/users",
        json={"email": "admin-added@alpha.test", "password": "admin-pass-123", "role": "member"},
        headers=h,
    )
    assert added.status_code == 201
    new_user_id = added.json()["id"]
    assert (await client.delete(f"/api/v1/admin/users/{new_user_id}", headers=h)).status_code == 204

    keys = await client.get(f"/api/v1/admin/workspaces/{ws_id}/keys", headers=h)
    assert len(keys.json()["keys"]) == 1
    minted = await client.post(f"/api/v1/admin/workspaces/{ws_id}/keys", json={"name": "ops"}, headers=h)
    assert minted.status_code == 201
    after = await client.get(f"/api/v1/admin/workspaces/{ws_id}/keys", headers=h)
    minted_id = next(k["id"] for k in after.json()["keys"] if k["prefix"] == minted.json()["prefix"])
    assert (await client.delete(f"/api/v1/admin/keys/{minted_id}", headers=h)).status_code == 204
    assert (await client.get("/api/v1/me", headers={"X-API-Key": minted.json()["api_key"]})).status_code == 401

    retention = await client.post("/api/v1/admin/retention/run", headers=h)
    assert retention.status_code == 200
    assert (await client.post("/api/v1/admin/retention/run")).status_code == 401


async def test_pr_webhook_token_and_payload_validation(client, monkeypatch, enqueued_runs):
    bootstrap_key = await db.ensure_bootstrap()
    async def _stub_create_run_record(workspace, req):
        run = Run(workspace_id=workspace.id, url=req.url, product=req.product, status="QUEUED")
        async with db.get_session() as session:
            session.add(run)
            await session.commit()
            await session.refresh(run)
        return run

    monkeypatch.setattr(api, "create_run_record", _stub_create_run_record)
    monkeypatch.setattr(api.github_app, "configured", lambda: False)

    assert (await client.post("/api/v1/webhooks/pr", json={"preview_url": "https://pr.example.com"})).status_code == 401
    assert (
        await client.post(
            "/api/v1/webhooks/pr",
            headers={"X-Webhook-Token": "wrong"},
            json={"preview_url": "https://pr.example.com"},
        )
    ).status_code == 401

    bad_json = await client.post(
        "/api/v1/webhooks/pr",
        headers={"X-Webhook-Token": ADMIN_TOKEN},
        content=b"not-json",
    )
    assert bad_json.status_code == 400

    missing = await client.post(
        "/api/v1/webhooks/pr", headers={"X-Webhook-Token": ADMIN_TOKEN}, json={"repo": "org/repo"}
    )
    assert missing.status_code == 422

    ok = await client.post(
        "/api/v1/webhooks/pr",
        headers={"X-Webhook-Token": ADMIN_TOKEN},
        json={"preview_url": "https://pr.example.com", "changed_files": ["src/app.py"]},
    )
    assert ok.status_code == 202
    assert ok.json()["status"] == "QUEUED"
    assert enqueued_runs == [ok.json()["run_id"]]

    gh = await client.post(
        "/api/v1/webhooks/github",
        headers={"X-Webhook-Token": ADMIN_TOKEN, "X-GitHub-Event": "deployment_status"},
        json={"deployment_status": {"environment_url": "https://pr.example.com/2"}},
    )
    assert gh.status_code == 202
    assert bootstrap_key  # bootstrap workspace exists for webhook targeting


@pytest.mark.parametrize("path", ["/api/v1/webhooks/billing/stripe", "/api/v1/webhooks/billing/razorpay"])
async def test_billing_webhooks_reject_invalid_signatures(client, path):
    r = await client.post(path, json={"type": "invoice.paid"}, headers={"stripe-signature": "bad", "x-razorpay-signature": "bad"})
    assert r.status_code == 400


async def test_api_rate_limit_returns_429_with_headers(client, seeded, monkeypatch):
    # get_settings() is lru_cached, so patch the settings object seen by the API.
    low_limit = api.get_settings().model_copy(update={"zentriq_rate_limit_per_minute": 2})
    monkeypatch.setattr(api, "get_settings", lambda: low_limit)
    ip_headers = {"X-Real-IP": "198.51.100.77", **seeded["alpha"]["headers"]}
    first = await client.get("/api/v1/me", headers=ip_headers)
    second = await client.get("/api/v1/me", headers=ip_headers)
    third = await client.get("/api/v1/me", headers=ip_headers)
    assert first.status_code == second.status_code == 200
    assert third.status_code == 429
    assert third.headers["X-RateLimit-Limit"] == "2"
    assert third.headers["X-RateLimit-Remaining"] == "0"
    assert int(third.headers["Retry-After"]) >= 1


async def test_public_pages_no_cache_seo_and_openapi(client, monkeypatch):
    for path in ("/", "/demo", "/docs", "/status", "/app", "/services", "/login", "/signup", "/terms", "/privacy"):
        r = await client.get(path)
        assert r.status_code == 200
        assert r.headers["cache-control"] == "no-cache"
        assert "__SITE_URL__" not in r.text

    for path in ("/", "/demo", "/docs", "/status", "/reset-password", "/services"):
        body = (await client.get(path)).text
        assert 'rel="canonical"' in body
        assert 'property="og:image"' in body
        assert 'name="twitter:card"' in body

    assert 'href="/healthz"' not in (await client.get("/status")).text
    assert (await client.get("/healthz")).status_code == 200

    spec = (await client.get("/api/openapi.json")).json()
    paths = spec["paths"]
    assert "/api/v1/auth/login" in paths
    assert "/api/v1/runs" in paths
    assert "/api/v1/webhooks/billing/stripe" not in paths
    assert "/api/v1/admin/overview" in paths
    tags = {t["name"] for t in spec["tags"]}
    assert {"Auth", "Runs", "Admin", "Webhooks"}.issubset(tags)
    assert (await client.get("/api/docs")).status_code == 200
