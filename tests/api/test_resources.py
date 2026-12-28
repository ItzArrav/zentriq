"""Workspace resource CRUD, validation and cross-tenant isolation."""

from __future__ import annotations

import os
from urllib.parse import parse_qs, urlparse

import pytest

pytestmark = pytest.mark.api


async def test_settings_update_validation_and_llm_config(client, seeded):
    h = seeded["alpha"]["headers"]
    bad = await client.patch(
        "/api/v1/settings", json={"webhook_url": "ftp://hooks.example.com"}, headers=h
    )
    assert bad.status_code == 422

    updated = await client.patch(
        "/api/v1/settings",
        json={
            "allowed_domains": ["https://app.example.com/login", ".EXAMPLE.com"],
            "webhook_url": "https://hooks.example.com/zentriq",
            "comment_mode": "failures",
            "skip_paths": ["/logout"],
        },
        headers=h,
    )
    assert updated.status_code == 200
    assert updated.json()["allowed_domains"] == ["app.example.com", "example.com"]
    assert updated.json()["comment_mode"] == "failures"

    read = await client.get("/api/v1/settings", headers=h)
    assert read.status_code == 200
    assert read.json()["webhook_url"] == "https://hooks.example.com/zentriq"
    assert read.json()["skip_paths"] == ["/logout"]
    assert isinstance(read.json()["providers"], list)

    bad_key = await client.post(
        "/api/v1/settings/llm", json={"provider": "openrouter", "api_key": "not-an-openrouter-key"}, headers=h
    )
    assert bad_key.status_code == 400

    models = await client.post(
        "/api/v1/settings/llm",
        json={"provider": "openrouter", "planner_model": "z-ai/glm-5.3:free"},
        headers=h,
    )
    assert models.status_code == 200
    assert models.json()["planner_model"] == "z-ai/glm-5.3:free"

    cleared = await client.delete("/api/v1/settings/llm-key", headers=h)
    assert cleared.status_code == 200


@pytest.mark.parametrize(
    ("resource", "payload"),
    [
        ("/api/v1/applications", {"name": "Staging App", "url": "https://staging.example.com"}),
        ("/api/v1/knowledge", {"kind": "assistant", "title": "Test policy", "body": "Use staging data."}),
        ("/api/v1/devices", {"name": "Pixel 7", "width": 412, "height": 915, "is_default": True}),
        ("/api/v1/schedules", {"name": "Nightly", "url": "https://app.example.com", "interval_minutes": 1440}),
        ("/api/v1/labels", {"name": "checkout"}),
    ],
)
async def test_resource_crud_and_workspace_isolation(client, seeded, resource, payload):
    alpha, beta = seeded["alpha"]["headers"], seeded["beta"]["headers"]
    list_keys = ("applications", "items", "devices", "schedules", "labels")

    async def _items(headers):
        body = (await client.get(resource, headers=headers)).json()
        return body[next(k for k in list_keys if k in body)]

    assert await _items(alpha) == []

    created = await client.post(resource, json=payload, headers=alpha)
    assert created.status_code == 201
    item_id = created.json()["id"]
    assert await _items(beta) == []
    assert len(await _items(alpha)) == 1

    item_url = f"{resource}/{item_id}"
    assert (await client.delete(item_url, headers=beta)).status_code == 404
    assert (await client.delete(item_url, headers=alpha)).status_code == 204
    assert await _items(alpha) == []


async def test_resource_validation_and_uniqueness(client, seeded):
    h = seeded["alpha"]["headers"]
    assert (
        await client.post(
            "/api/v1/applications", json={"name": "Bad", "url": "file:///etc/passwd"}, headers=h
        )
    ).status_code == 422
    assert (
        await client.post("/api/v1/schedules", json={"url": "not-a-url"}, headers=h)
    ).status_code == 422
    assert (
        await client.post("/api/v1/devices", json={"name": "Tiny", "width": 10}, headers=h)
    ).status_code == 422

    assert (await client.post("/api/v1/labels", json={"name": "checkout"}, headers=h)).status_code == 201
    assert (await client.post("/api/v1/labels", json={"name": "checkout"}, headers=h)).status_code == 409


async def test_schedule_toggle_and_default_device(client, seeded):
    h = seeded["alpha"]["headers"]
    s1 = await client.post(
        "/api/v1/schedules", json={"url": "https://app.example.com"}, headers=h
    )
    s2 = await client.post(
        "/api/v1/schedules", json={"url": "https://app.example.com"}, headers=h
    )
    sid = s1.json()["id"]
    toggled = await client.patch(f"/api/v1/schedules/{sid}", headers=h)
    assert toggled.json() == {"id": sid, "enabled": False}
    assert (await client.patch(f"/api/v1/schedules/{sid}", headers=seeded["beta"]["headers"])).status_code == 404
    assert (await client.delete(f"/api/v1/schedules/{s2.json()['id']}", headers=h)).status_code == 204

    d1 = await client.post("/api/v1/devices", json={"name": "Phone", "is_default": True}, headers=h)
    d2 = await client.post("/api/v1/devices", json={"name": "Tablet", "is_default": True}, headers=h)
    devices = (await client.get("/api/v1/devices", headers=h)).json()["devices"]
    assert len(devices) == 2
    defaults = {d["id"]: d["is_default"] for d in devices}
    assert defaults[d1.json()["id"]] is False
    assert defaults[d2.json()["id"]] is True


async def test_members_and_invites_single_use(client, seeded):
    h = seeded["alpha"]["headers"]
    members = await client.get("/api/v1/members", headers=h)
    assert members.status_code == 200
    assert [m["email"] for m in members.json()["members"]] == ["owner@alpha.test"]

    added = await client.post(
        "/api/v1/members",
        json={"email": "qa@alpha.test", "password": "member-pass-123", "role": "member"},
        headers=h,
    )
    assert added.status_code == 201
    assert added.json()["has_password"] is True
    conflict = await client.post(
        "/api/v1/members",
        json={"email": "QA@alpha.test", "password": "member-pass-123"},
        headers=h,
    )
    assert conflict.status_code == 409

    invite = await client.post(
        "/api/v1/invites", json={"email": "guest@alpha.test", "role": "member"}, headers=h
    )
    assert invite.status_code == 201
    token = parse_qs(urlparse(invite.json()["invite_url"]).query)["token"][0]
    assert (await client.get("/api/v1/invites", headers=h)).json()["invites"][0]["email"] == "guest@alpha.test"
    assert (await client.get("/api/v1/invites", headers=seeded["beta"]["headers"])).json()["invites"] == []

    accept = await client.post(
        "/api/v1/invites/accept", json={"token": token, "password": "guest-pass-123"}
    )
    assert accept.status_code == 200
    assert accept.json()["workspace"] == "Alpha QA"
    replay = await client.post(
        "/api/v1/invites/accept", json={"token": token, "password": "guest-pass-123"}
    )
    assert replay.status_code == 404
    login = await client.post(
        "/api/v1/auth/login", json={"email": "guest@alpha.test", "password": "guest-pass-123"}
    )
    assert login.status_code == 200


async def test_inbox_and_synthetic_test_data(client, seeded):
    h = seeded["alpha"]["headers"]
    assert (
        await client.post("/api/v1/inbox/fax", json={"body": "nope"}, headers=h)
    ).status_code == 422
    received = await client.post(
        "/api/v1/inbox/email",
        json={"from": "qa@example.com", "subject": "OTP", "body": "123456"},
        headers=h,
    )
    assert received.status_code == 201
    assert received.json()["channel"] == "email"
    inbox = await client.get("/api/v1/inbox", headers=h)
    assert len(inbox.json()["messages"]) == 1
    assert (await client.get("/api/v1/inbox", headers=seeded["beta"]["headers"])).json()["messages"] == []

    generated = await client.post("/api/v1/test-data", json={"kind": "email", "count": 3})
    assert generated.status_code == 200
    assert len(generated.json()["values"]) == 3
    assert all("@example.test" in v for v in generated.json()["values"])
    assert (await client.post("/api/v1/test-data", json={"count": 0})).status_code == 422


async def test_workspace_rename_and_create(client, seeded):
    h = seeded["alpha"]["headers"]
    renamed = await client.patch("/api/v1/workspace", json={"name": "Alpha Renamed"}, headers=h)
    assert renamed.status_code == 200
    assert renamed.json()["name"] == "Alpha Renamed"

    admin = {"X-Admin-Token": os.environ["ZENTRIQ_ADMIN_TOKEN"]}
    body = {"name": "Gamma QA", "email": "owner@gamma.test", "plan": "starter"}
    assert (await client.post("/api/v1/workspaces", json=body, headers=h)).status_code == 403
    created = await client.post("/api/v1/workspaces", json=body, headers=admin)
    assert created.status_code == 201
    assert created.json()["workspace"]["name"] == "Gamma QA"
    assert (await client.get("/api/v1/me", headers={"X-API-Key": created.json()["api_key"]})).status_code == 200
