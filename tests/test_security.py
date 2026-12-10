from __future__ import annotations

import pytest

from zentriq.security import SSRFGuard, host_is_public, is_safe_label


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
