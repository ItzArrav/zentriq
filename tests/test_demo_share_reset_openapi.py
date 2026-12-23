"""Regression tests: demo fixtures, password reset/share tokens, OpenAPI hygiene."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from pydantic import ValidationError

import zentriq as _zentriq_pkg
from zentriq import share
from zentriq.schemas import PasswordResetConfirmIn, ShareCreateIn
from zentriq.security import generate_reset_token, hash_reset_token, reset_token_usable

UI_DIR = Path(_zentriq_pkg.__file__).resolve().parent / "ui"
DEMO_DIR = UI_DIR / "static" / "demo"


def _demo(kind: str) -> dict:
    return json.loads((DEMO_DIR / f"demo-{kind}.json").read_text(encoding="utf-8"))


def _counts(cases: list[dict]) -> dict:
    counts = {"TOTAL": len(cases), "PASS": 0, "FAIL": 0, "BLOCKED": 0, "NOT_RUN": 0}
    for case in cases:
        counts[case["status"]] = counts.get(case["status"], 0) + 1
    return counts


def test_mobile_demo_counts_match_cases_and_heal_showcase() -> None:
    data = _demo("mobile")
    cases = {c["id"]: c for c in data["plan"]["test_cases"]}
    assert _counts(list(cases.values())) == {
        k: data["run"]["counts"][k] for k in ("TOTAL", "PASS", "FAIL", "BLOCKED", "NOT_RUN")
    }
    heal = cases["TC-003"]
    assert heal["status"] == "PASS" and heal["healed"] is True
    assert heal["locator_strategy"] == "placeholder" and heal["target_locator"] == "Username"
    assert heal["original_locator"] == "label:Username"
    viewport = cases["TC-004"]
    assert viewport["status"] == "FAIL" and viewport["healed"] is False
    assert viewport["locator_strategy"] == "none" and viewport["target_locator"] == ""
    assert viewport["mobile"]["viewport"] == {"width": 390, "height": 844}
    assert viewport["mobile"]["small_targets"] == 2
    assert "2 tap targets under 44px (Username, Password)" in viewport["actual_result"]
    report = data["plan"]["optimization_report"]
    assert report["counts"]["locator_hardened"] == 1
    assert "1 locator(s) to harden" in report["summary"]
    memory = data["events"][4]["payload"]["memories"][0]
    assert "placeholder:Username" in memory and "saucedemo.com" in memory
    assert "Learn more" not in memory


def test_pr_demo_counts_match_cases() -> None:
    data = _demo("pr")
    cases = data["plan"]["test_cases"]
    assert len(cases) == 3
    assert _counts(cases) == {
        k: data["run"]["counts"][k] for k in ("TOTAL", "PASS", "FAIL", "BLOCKED", "NOT_RUN")
    }


def test_reset_token_hashing_and_usability() -> None:
    raw = generate_reset_token()
    assert raw.startswith("zq_reset_")
    digest = hash_reset_token(raw)
    assert digest != raw and len(digest) == 64
    now = datetime.now(UTC)
    assert reset_token_usable(now + timedelta(hours=1), None, now) is True
    assert reset_token_usable(now + timedelta(hours=1), now, now) is False
    assert reset_token_usable(now - timedelta(seconds=1), None, now) is False
    assert reset_token_usable(None, None, now) is False


def test_share_token_lifecycle() -> None:
    token, record = share.new_share_record(7)
    assert token.startswith("zq_share_")
    assert record["token_hash"] != token
    assert share.share_is_valid(record, token) is True
    assert share.share_is_valid(record, "zq_share_wrong") is False
    assert share.share_is_valid(None, token) is False
    assert share.share_is_valid({}, token) is False
    expired = dict(record)
    expired["expires_at"] = (datetime.now(UTC) - timedelta(days=1)).isoformat()
    assert share.share_is_valid(expired, token) is False


def test_reset_and_share_schemas() -> None:
    with pytest.raises(ValidationError):
        PasswordResetConfirmIn(token="x" * 24, password="short")
    ok = PasswordResetConfirmIn(token="x" * 24, password="long-enough")
    assert ok.password == "long-enough"
    with pytest.raises(ValidationError):
        ShareCreateIn(expires_days=0)
    with pytest.raises(ValidationError):
        ShareCreateIn(expires_days=366)


def test_openapi_schema_hides_pages_and_tags_api() -> None:
    from zentriq.api import app

    schema = app.openapi()
    paths = schema["paths"]
    for hidden in ("/", "/app", "/login", "/healthz", "/auth/google", "/api/docs", "/demo"):
        assert hidden not in paths, hidden
    for public in ("/api/v1/runs", "/api/v1/rag/search", "/api/v1/assistant", "/api/v1/auth/login"):
        assert public in paths, public
    assert paths["/api/v1/runs"]["post"]["tags"] == ["Runs"]
    assert "Memory / RAG" in paths["/api/v1/rag/search"]["get"]["tags"]
    assert "Assistant" in paths["/api/v1/assistant"]["post"]["tags"]
    assert "Auth" in paths["/api/v1/auth/login"]["post"]["tags"]
    for path, ops in paths.items():
        if path.startswith("/api/v1/"):
            for op in ops.values():
                assert op.get("tags"), f"{path} has no OpenAPI tag"


def test_console_guest_gate_and_demo_guards() -> None:
    html = (UI_DIR / "index.html").read_text(encoding="utf-8")
    assert 'id="visitor-gate"' in html
    assert "Explore live demo" in html
    assert "showVisitorGate()" in html
    assert "function demoApi" in html
    assert "bg-ink/95" not in html
    assert html.index('id="results-split"') < html.index('id="pr-report"')


def test_login_links_to_real_reset_flow() -> None:
    html = (UI_DIR / "login.html").read_text(encoding="utf-8")
    assert 'href="/forgot-password"' in html
    assert 'href="/docs#account"' not in html
    reset = (UI_DIR / "reset-password.html").read_text(encoding="utf-8")
    assert "/api/v1/auth/password-reset/request" in reset
    assert "/api/v1/auth/password-reset/confirm" in reset
