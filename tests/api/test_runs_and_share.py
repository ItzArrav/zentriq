"""Runs, SSE, artifacts, screenshots and public share-link HTTP contracts."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import parse_qs, urlparse

import pytest

import zentriq.api as api
from zentriq import db
from zentriq.events import bus
from zentriq.models import Run
from zentriq.share import hash_share_token

pytestmark = pytest.mark.api


async def test_create_run_202_and_poll(client, seeded, monkeypatch, enqueued_runs):
    async def _stub_create_run_record(workspace, req):
        run = Run(
            workspace_id=workspace.id,
            url=req.url,
            product=req.product,
            status="QUEUED",
        )
        async with db.get_session() as session:
            session.add(run)
            await session.commit()
            await session.refresh(run)
        return run

    monkeypatch.setattr(api, "create_run_record", _stub_create_run_record)

    h = seeded["alpha"]["headers"]
    r = await client.post("/api/v1/runs", json={"url": "https://app.example.com/login"}, headers=h)
    assert r.status_code == 202
    body = r.json()
    assert body["status"] == "QUEUED"
    assert body["events_url"] == f"/api/v1/runs/{body['run_id']}/events"
    assert enqueued_runs == [body["run_id"]]
    assert "X-RateLimit-Limit" in r.headers

    polled = await client.get(f"/api/v1/runs/{body['run_id']}", headers=h)
    assert polled.status_code == 200
    assert polled.json()["run"]["id"] == body["run_id"]
    assert "artifacts" in polled.json()
    assert (await client.get("/api/v1/runs", headers=h)).json()["runs"][0]["id"] == body["run_id"]
    assert (await client.get(f"/api/v1/runs/{body['run_id']}", headers=seeded["beta"]["headers"])).status_code == 404

    bad = await client.post("/api/v1/runs", json={"url": "x"}, headers=h)
    assert bad.status_code == 422


async def test_run_lookup_audit_and_isolation(client, seeded, make_run):
    run = await make_run(status="COMPLETED")
    h = seeded["alpha"]["headers"]
    other = seeded["beta"]["headers"]

    assert (await client.get("/api/v1/runs/not-a-uuid", headers=h)).status_code == 400
    assert (await client.get(f"/api/v1/runs/{run['id']}", headers=h)).status_code == 200
    assert (await client.get(f"/api/v1/runs/{run['id']}", headers=other)).status_code == 404
    assert (await client.get(f"/api/v1/runs/{run['id']}/audit", headers=h)).status_code == 404
    assert (await client.get(f"/api/v1/runs/{run['id']}/audit", headers=other)).status_code == 404
    assert (await client.get("/api/v1/runs", headers=other)).json()["runs"] == []


async def test_event_history_and_sse_stream(client, seeded, make_run):
    run = await make_run(status="COMPLETED")
    h = seeded["alpha"]["headers"]
    await bus.emit(run["id"], "run_started", phase="crawl", message="Crawl started")
    await bus.emit(run["id"], "run_completed", phase="report", message="Audit complete")

    history = await client.get(f"/api/v1/runs/{run['id']}/events/history", headers=h)
    assert history.status_code == 200
    events = history.json()["events"]
    assert [e["type"] for e in events] == ["run_started", "run_completed"]
    tail = await client.get(f"/api/v1/runs/{run['id']}/events/history?after=1", headers=h)
    assert [e["type"] for e in tail.json()["events"]] == ["run_completed"]

    assert (await client.get(f"/api/v1/runs/{run['id']}/events")).status_code == 401
    assert (await client.get(f"/api/v1/runs/{run['id']}/events", headers=seeded["beta"]["headers"])).status_code == 404

    async with client.stream("GET", f"/api/v1/runs/{run['id']}/events", headers=h) as stream:
        assert stream.status_code == 200
        assert stream.headers["content-type"].startswith("text/event-stream")
        assert stream.headers["cache-control"] == "no-cache"
        chunks = [chunk async for chunk in stream.aiter_text()]
    payload = "".join(chunks)
    assert "event: run_started" in payload
    assert "event: run_completed" in payload


async def test_artifacts_and_screenshots_are_scoped(client, seeded, make_run):
    run = await make_run(status="COMPLETED")
    h = seeded["alpha"]["headers"]
    other = seeded["beta"]["headers"]
    run_dir = api.settings.runs_dir / run["id"]
    (run_dir / "tests").mkdir(parents=True, exist_ok=True)
    (run_dir / "tests" / "test_zentriq_suite.py").write_text("def test_ok(): pass\n", encoding="utf-8")
    (run_dir / "screenshots").mkdir(parents=True, exist_ok=True)
    (run_dir / "screenshots" / "tc-001.png").write_bytes(b"\x89PNG\r\n\x1a\n")

    pytest_file = await client.get(f"/api/v1/runs/{run['id']}/artifacts/pytest", headers=h)
    assert pytest_file.status_code == 200
    assert "test_ok" in pytest_file.text
    assert (await client.get(f"/api/v1/runs/{run['id']}/artifacts/pytest", headers=other)).status_code == 404
    assert (await client.get(f"/api/v1/runs/{run['id']}/artifacts/unknown", headers=h)).status_code == 404
    assert (await client.get(f"/api/v1/runs/{run['id']}/artifacts/report", headers=h)).status_code == 404
    assert (await client.get("/api/v1/runs/bad-id/artifacts/report", headers=h)).status_code == 400

    shot = await client.get(f"/api/v1/runs/{run['id']}/screenshots/tc-001.png", headers=h)
    assert shot.status_code == 200
    assert shot.headers["content-type"] == "image/png"
    assert (await client.get(f"/api/v1/runs/{run['id']}/screenshots/tc-001.png", headers=other)).status_code == 404
    assert (await client.get(f"/api/v1/runs/{run['id']}/screenshots/tc-001.jpg", headers=h)).status_code == 400
    assert (await client.get(f"/api/v1/runs/{run['id']}/screenshots/..%2Fsecret.png", headers=h)).status_code in (400, 404)


async def test_share_lifecycle_public_sanitization_and_revocation(client, seeded, make_run):
    plan: dict[str, Any] = {
        "target_url": "https://app.example.com/login",
        "test_cases": [
            {
                "id": "TC-001",
                "title": "Login",
                "status": "PASS",
                "steps": ["Open login"],
                "screenshot_path": "/var/data/runs/abc/screenshots/tc-001.png",
                "internal_notes": "must not leak",
            }
        ],
    }
    run = await make_run(status="COMPLETED", plan=plan)
    h = seeded["alpha"]["headers"]
    run_dir = api.settings.runs_dir / run["id"] / "screenshots"
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "tc-001.png").write_bytes(b"\x89PNG\r\n\x1a\n")

    created = await client.post(f"/api/v1/runs/{run['id']}/share", json={"expires_days": 7}, headers=h)
    assert created.status_code == 200
    token = parse_qs(urlparse(created.json()["share_url"]).query)["token"][0]
    assert token.startswith("zq_share_")

    public = await client.get(f"/api/v1/public/runs/{run['id']}?token={token}")
    assert public.status_code == 200
    case = public.json()["plan"]["test_cases"][0]
    assert case["screenshot_path"] == "tc-001.png"
    assert "internal_notes" not in case
    assert public.json()["run"]["counts"]["PASS"] == 1

    shot = await client.get(f"/api/v1/public/runs/{run['id']}/screenshots/tc-001.png?token={token}")
    assert shot.status_code == 200
    assert (await client.get(f"/api/v1/public/runs/{run['id']}/screenshots/tc-999.png?token={token}")).status_code == 404
    assert (await client.get(f"/api/v1/public/runs/{run['id']}?token=wrong-token")).status_code == 404
    assert (await client.get(f"/api/v1/public/runs/{run['id']}")).status_code == 404
    assert (await client.post(f"/api/v1/runs/{run['id']}/share", json={"expires_days": 400}, headers=h)).status_code == 422
    assert (await client.post(f"/api/v1/runs/{run['id']}/share", json={}, headers=seeded["beta"]["headers"])).status_code == 404

    revoked = await client.delete(f"/api/v1/runs/{run['id']}/share", headers=h)
    assert revoked.status_code == 200
    assert revoked.json() == {"revoked": True}
    assert (await client.get(f"/api/v1/public/runs/{run['id']}?token={token}")).status_code == 404


async def test_code_review_outcome_lifecycle(client, seeded, make_run):
    review = {
        "status": "completed",
        "findings": [{"id": "crfind001", "file": "auth/login.py", "line": 5, "category": "injection", "severity": "high", "confidence": 0.9, "issue": "sqli", "fix": "parameterize"}],
        "meta": {"source": "eval_replay"},
        "gate": {"code_gate": "PASS", "gate_mode": "shadow"},
        "counts": {"total": 1},
    }
    run = await make_run(status="COMPLETED", stats={"code_review": review})
    h = seeded["alpha"]["headers"]
    other = seeded["beta"]["headers"]

    ok = await client.post(
        f"/api/v1/runs/{run['id']}/code-review/outcomes",
        json={"finding_id": "crfind001", "verdict": "false_positive"},
        headers=h,
    )
    assert ok.status_code == 200
    assert ok.json()["verdict_counts"] == {"false_positive": 1}

    again = await client.post(
        f"/api/v1/runs/{run['id']}/code-review/outcomes",
        json={"finding_id": "crfind001", "verdict": "accepted"},
        headers=h,
    )
    assert again.status_code == 200 and again.json()["outcomes_recorded"] == 1

    assert (
        await client.post(
            f"/api/v1/runs/{run['id']}/code-review/outcomes",
            json={"finding_id": "crfind001", "verdict": "accepted"},
            headers=other,
        )
    ).status_code == 404
    assert (
        await client.post(
            f"/api/v1/runs/{run['id']}/code-review/outcomes",
            json={"finding_id": "missing1", "verdict": "accepted"},
            headers=h,
        )
    ).status_code == 404
    assert (
        await client.post(
            f"/api/v1/runs/{run['id']}/code-review/outcomes",
            json={"finding_id": "crfind001", "verdict": "maybe"},
            headers=h,
        )
    ).status_code == 422

    detail = await client.get(f"/api/v1/runs/{run['id']}", headers=h)
    stored = detail.json()["run"]["stats"]["code_review"]
    assert stored["outcomes"]["crfind001"]["verdict"] == "accepted"
    assert stored["meta"]["source"] == "eval_replay"


async def test_expired_share_token_is_rejected(client, make_run):
    raw = "zq_share_expired_sample_token"
    expired = {
        "token_hash": hash_share_token(raw),
        "created_at": (datetime.now(UTC) - timedelta(days=2)).isoformat(),
        "expires_at": (datetime.now(UTC) - timedelta(days=1)).isoformat(),
    }
    run = await make_run(stats={"share": expired})
    assert (await client.get(f"/api/v1/public/runs/{run['id']}?token={raw}")).status_code == 404
