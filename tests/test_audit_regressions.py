"""Regression tests for the follow-up audit: theme classes, landing
accessibility cleanup, status page, signup validation and device presets."""

from __future__ import annotations

from pathlib import Path

import zentriq as _pkg

UI_DIR = Path(_pkg.__file__).resolve().parent / "ui"


def _read(name: str) -> str:
    return (UI_DIR / name).read_text(encoding="utf-8")


def test_theme_toggle_never_leaves_dark_and_light_together() -> None:
    html = _read("index.html")
    assert 'classList.toggle("dark", mode !== "light")' in html
    head = html.split("</head>")[0]
    assert "zq_theme" in head  # applied before first paint


def test_signup_password_has_native_minlength() -> None:
    html = _read("signup.html")
    assert 'id="password"' in html
    assert 'minlength="8"' in html


def test_landing_mobile_drawer_accessibility_and_status() -> None:
    html = _read("landing.html")
    drawer = html.split('id="mnav"')[1].split("</header>")[0]
    assert "Solutions" in drawer
    assert "Run an audit" not in drawer  # top bar already carries the CTA
    assert 'id="mnav-icon-close"' in html
    assert html.count('aria-expanded="false"') >= 5  # mnav toggle + FAQ summaries
    assert '<img src=""' not in html
    assert 'href="/healthz"' not in html
    assert 'href="/status"' in html


def test_status_route_exists_but_stays_out_of_openapi() -> None:
    from zentriq.api import app

    paths = {getattr(r, "path", "") for r in app.routes}
    assert "/status" in paths
    assert "/status" not in app.openapi()["paths"]


def test_device_presets_are_builtin_and_both_selects_populated() -> None:
    html = _read("index.html")
    for name in ("iPhone 14", "iPhone SE", "Pixel 7", "iPad"):
        assert name in html
    assert "function populateDeviceSelects" in html
    assert 'id="device-custom-wrap"' in html
    assert "builtin-custom" in html
    assert "populateDeviceSelects([])" in html  # runs before any API/demo boot path


def test_html_responses_revalidate() -> None:
    src = (UI_DIR.parent / "api.py").read_text(encoding="utf-8")
    assert "_html_no_cache" in src
    assert "Cache-Control" in src
