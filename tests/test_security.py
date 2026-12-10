from __future__ import annotations

import socket

import pytest

from zentriq import security
from zentriq.security import DNSFailure, SSRFGuard, host_is_public, is_safe_label


def test_destructive_actions_are_blocked():
    assert is_safe_label("Delete account") is False
    assert is_safe_label("Log out") is False
    assert is_safe_label("Proceed to checkout") is False
    assert is_safe_label("Sign in") is True
    assert is_safe_label("Save changes") is True


@pytest.mark.asyncio
async def test_private_hosts_are_not_public():
    assert await host_is_public("127.0.0.1") is False
    assert await host_is_public("localhost") is False
    assert await host_is_public("::1") is False
    assert await host_is_public("169.254.169.254") is False
    assert await host_is_public("10.0.0.5") is False


@pytest.mark.asyncio
async def test_guard_rejects_non_http_and_credentials():
    guard = SSRFGuard()
    for bad in ("ftp://example.com", "file:///etc/passwd", "http://user:pass@example.com"):
        with pytest.raises(ValueError):
            await guard.validate_target(bad)


@pytest.mark.asyncio
async def test_guard_rejects_loopback_target():
    guard = SSRFGuard()
    with pytest.raises(ValueError, match="private"):
        await guard.validate_target("http://127.0.0.1:8000/admin")


@pytest.mark.asyncio
async def test_guard_allow_private_override():
    guard = SSRFGuard(allow_private=True)
    assert await guard.validate_target("http://127.0.0.1:3000") == "http://127.0.0.1:3000"


@pytest.mark.asyncio
async def test_dns_failure_is_not_reported_as_private(monkeypatch):
    def boom(host: str):
        raise DNSFailure("Temporary failure in name resolution")

    monkeypatch.setattr(security, "_resolve", boom)
    guard = SSRFGuard()
    with pytest.raises(ValueError, match="Could not resolve"):
        await guard.validate_target("https://www.linkedin.com")


def test_resolver_retries_transient_dns_errors(monkeypatch):
    calls = {"n": 0}
    real = socket.getaddrinfo

    def flaky(host, port, *args, **kwargs):
        calls["n"] += 1
        if calls["n"] < 3:
            raise socket.gaierror(-3, "Temporary failure in name resolution")
        return real(host, port, *args, **kwargs)

    monkeypatch.setattr(security.socket, "getaddrinfo", flaky)
    monkeypatch.setattr(security.time, "sleep", lambda _: None)
    ips = security._resolve("www.linkedin.com")
    assert calls["n"] == 3
    assert ips


@pytest.mark.asyncio
async def test_concurrent_lookups_resolve_once(monkeypatch):
    import asyncio
    import ipaddress
    import time as _time

    calls = {"n": 0}

    def slow(host: str):
        calls["n"] += 1
        _time.sleep(0.05)
        return [ipaddress.ip_address("93.184.216.34")]

    monkeypatch.setattr(security, "_resolve", slow)
    security._resolve_cache.clear()
    security._resolve_locks.clear()

    results = await asyncio.gather(*(host_is_public("example.com") for _ in range(5)))
    assert all(results)
    assert calls["n"] == 1


@pytest.mark.asyncio
async def test_hostname_is_normalised_before_resolution(monkeypatch):
    import ipaddress

    seen: dict[str, str] = {}

    def fake(host: str):
        seen["host"] = host
        return [ipaddress.ip_address("93.184.216.34")]

    monkeypatch.setattr(security, "_resolve", fake)
    security._resolve_cache.clear()
    assert await host_is_public("WWW.LinkedIn.COM.") is True
    assert seen["host"] == "www.linkedin.com"


def test_stripe_signature_verification(monkeypatch):
    import hashlib
    import hmac
    from types import SimpleNamespace

    from zentriq import billing

    monkeypatch.setattr(
        billing,
        "get_settings",
        lambda: SimpleNamespace(stripe_webhook_secret="whsec_test", razorpay_webhook_secret="rzp_test"),
    )
    payload = b'{"type":"checkout.session.completed"}'
    timestamp = "1700000000"
    signature = hmac.new(
        b"whsec_test", f"{timestamp}.".encode() + payload, hashlib.sha256
    ).hexdigest()
    assert billing.verify_stripe_signature(payload, f"t={timestamp},v1={signature}")
    assert not billing.verify_stripe_signature(payload, "t=1,v1=deadbeef")


def test_billing_event_parsing(monkeypatch):
    from zentriq import billing

    event = {
        "type": "checkout.session.completed",
        "data": {"object": {"metadata": {"workspace_id": "abc", "plan": "pro"}}},
    }
    assert billing.plan_from_event(event, "stripe") == ("abc", "pro")
    razor = {
        "event": "payment.captured",
        "payload": {"payment": {"entity": {"notes": {"workspace_id": "abc", "plan": "starter"}}}},
    }
    assert billing.plan_from_event(razor, "razorpay") == ("abc", "starter")


def test_github_app_jwt(monkeypatch):
    from types import SimpleNamespace

    import jwt
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa

    from zentriq import github_app

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem = key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode()
    monkeypatch.setattr(
        github_app,
        "get_settings",
        lambda: SimpleNamespace(github_app_id="12345", github_app_private_key=pem),
    )
    token = github_app.app_jwt()
    decoded = jwt.decode(token, key.public_key(), algorithms=["RS256"], options={"verify_exp": False})
    assert decoded["iss"] == "12345"
