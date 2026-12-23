"""API-key auth, SSRF protection and destructive-action guardrails."""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import ipaddress
import os
import secrets
import socket
import time
from urllib.parse import urlparse

from fastapi import HTTPException, Request

API_KEY_PREFIX = "zq_live_"

# Elements a generated test is never allowed to touch.
DESTRUCTIVE_WORDS = (
    "delete",
    "remove",
    "destroy",
    "deactivate",
    "cancel subscription",
    "checkout",
    "purchase",
    "pay now",
    "place order",
    "logout",
    "log out",
    "sign out",
)


# Only network schemes are ever allowed through the Playwright route handler.
# file://, chrome://, javascript:, data:/blob: navigation and browser-internal
# schemes are explicitly blocked before any request leaves the process.
ALLOWED_REQUEST_SCHEMES = frozenset({"http", "https", "ws", "wss"})
BLOCKED_URL_SCHEMES = frozenset(
    {
        "file",
        "chrome",
        "chrome-extension",
        "chrome-untrusted",
        "devtools",
        "view-source",
        "javascript",
        "data",
        "blob",
        "about",
        "ftp",
        "jar",
        "vbscript",
        "edge",
        "brave",
    }
)


def url_scheme(url: str) -> str:
    try:
        return (urlparse(url.strip()).scheme or "").lower()
    except Exception:
        return ""


def is_blocked_url_scheme(url: str) -> bool:
    scheme = url_scheme(url)
    return scheme in BLOCKED_URL_SCHEMES or scheme not in ALLOWED_REQUEST_SCHEMES


def sanitize_url_for_audit(url: str) -> str:
    """Keep scheme/host/path only; drop credentials, query strings and fragments."""
    try:
        parsed = urlparse((url or "").strip())
        host = parsed.hostname or ""
        if parsed.port:
            host = f"{host}:{parsed.port}"
        path = (parsed.path or "/")[:160]
        return f"{parsed.scheme}://{host}{path}" if parsed.scheme else path
    except Exception:
        return "[invalid-url]"


def generate_reset_token() -> str:
    """Raw password-reset token; only its SHA-256 hash is stored."""
    return "zq_reset_" + secrets.token_urlsafe(32)


def hash_reset_token(raw: str) -> str:
    return hashlib.sha256((raw or "").strip().encode("utf-8")).hexdigest()


def reset_token_usable(expires_at, used_at, now) -> bool:  # noqa: ANN001 - datetimes from ORM
    """A reset token is usable only while unused and unexpired."""
    if used_at is not None:
        return False
    if expires_at is None:
        return False
    try:
        return now < expires_at
    except TypeError:
        return False


def generate_api_key() -> str:
    return API_KEY_PREFIX + secrets.token_urlsafe(24)


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return "scrypt$" + salt.hex() + "$" + digest.hex()


def verify_password(password: str, stored: str | None) -> bool:
    if not stored:
        return False
    try:
        scheme, salt_hex, digest_hex = stored.split("$")
        if scheme != "scrypt":
            return False
        digest = hashlib.scrypt(password.encode("utf-8"), salt=bytes.fromhex(salt_hex), n=2**14, r=8, p=1, dklen=32)
        return hmac.compare_digest(digest.hex(), digest_hex)
    except Exception:
        return False


def hash_api_key(raw: str) -> str:
    return hashlib.sha256(raw.strip().encode("utf-8")).hexdigest()


def key_prefix(raw: str) -> str:
    raw = raw.strip()
    return raw[:12]


def is_safe_label(*values: str) -> bool:
    """Block destructive/irreversible actions in generated test steps."""
    blob = " ".join(v or "" for v in values).lower()
    return not any(word in blob for word in DESTRUCTIVE_WORDS)


# --------------------------------------------------------------------------
# SSRF guard
# --------------------------------------------------------------------------

_PRIVATE_NETS = [
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),  # cloud metadata
    ipaddress.ip_network("100.64.0.0/10"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
]

_resolve_cache: dict[str, tuple[float, bool]] = {}
_resolve_locks: dict[str, asyncio.Lock] = {}
_CACHE_TTL = 300.0
_NEGATIVE_TTL = 5.0


class DNSFailure(RuntimeError):
    """Hostname lookup failed after retries (transient resolver error)."""


def _ip_is_public(ip: ipaddress._BaseAddress) -> bool:
    if (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_reserved
        or ip.is_multicast
        or ip.is_unspecified
    ):
        return False
    return not any(ip in net for net in _PRIVATE_NETS)


def _literal_ip(host: str) -> ipaddress._BaseAddress | None:
    try:
        return ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        return None


def _resolve(host: str) -> list[ipaddress._BaseAddress]:
    """Resolve with retries: Docker's embedded DNS occasionally returns EAI_AGAIN."""
    last: Exception | None = None
    for attempt in range(3):
        try:
            infos = socket.getaddrinfo(host, None)
        except socket.gaierror as exc:
            last = exc
            if attempt < 2:
                time.sleep(0.15 * (attempt + 1))
            continue
        out: list[ipaddress._BaseAddress] = []
        for info in infos:
            addr = info[4][0].split("%")[0]
            ip = _literal_ip(addr)
            if ip is not None:
                out.append(ip)
        return out
    raise DNSFailure(str(last))


async def host_is_public(host: str) -> bool:
    host = host.strip().rstrip(".").lower()
    ip = _literal_ip(host)
    if ip is not None:
        return _ip_is_public(ip)
    now = time.monotonic()
    cached = _resolve_cache.get(host)
    if cached:
        ttl = _CACHE_TTL if cached[1] else _NEGATIVE_TTL
        if now - cached[0] < ttl:
            return cached[1]
    # A page load fires dozens of requests at one host; resolve it once.
    if len(_resolve_locks) > 512:
        _resolve_locks.clear()
    lock = _resolve_locks.setdefault(host, asyncio.Lock())
    async with lock:
        cached = _resolve_cache.get(host)
        if cached:
            ttl = _CACHE_TTL if cached[1] else _NEGATIVE_TTL
            if time.monotonic() - cached[0] < ttl:
                return cached[1]
        ips = await asyncio.get_running_loop().run_in_executor(None, _resolve, host)
        allowed = bool(ips) and all(_ip_is_public(ip) for ip in ips)
        _resolve_cache[host] = (time.monotonic(), allowed)
        return allowed


async def host_is_public_fresh(host: str) -> bool:
    """Resolve without the 5-minute cache so DNS rebinding cannot bypass request checks."""
    host = host.strip().rstrip(".").lower()
    ip = _literal_ip(host)
    if ip is not None:
        return _ip_is_public(ip)
    try:
        ips = await asyncio.get_running_loop().run_in_executor(None, _resolve, host)
    except DNSFailure:
        return False
    return bool(ips) and all(_ip_is_public(ip) for ip in ips)


class SSRFGuard:
    """Validates the initial target URL and every subresource the browser loads."""

    def __init__(self, allow_private: bool = False) -> None:
        self.allow_private = allow_private
        self._denied: set[str] = set()
        self.blocked: list[dict[str, str]] = []

    def record_blocked(self, url: str, reason: str) -> None:
        safe = sanitize_url_for_audit(url)
        reason = reason[:80]
        if any(item.get("url") == safe and item.get("reason") == reason for item in self.blocked):
            return
        if len(self.blocked) < 100:
            self.blocked.append({"url": safe, "reason": reason})

    def blocked_stats(self) -> dict:
        counts: dict[str, int] = {}
        for item in self.blocked:
            reason = item.get("reason") or "blocked"
            counts[reason] = counts.get(reason, 0) + 1
        return {
            "count": len(self.blocked),
            "by_reason": counts,
            "samples": self.blocked[:10],
        }

    async def validate_target(self, url: str) -> str:
        parsed = urlparse(url.strip())
        if parsed.scheme not in ("http", "https"):
            raise ValueError("Only http:// and https:// targets are allowed")
        if not parsed.hostname:
            raise ValueError("URL is missing a hostname")
        if parsed.username or parsed.password:
            raise ValueError("Credentials in URLs are not allowed")
        if self.allow_private:
            return url
        try:
            public = await host_is_public(parsed.hostname)
        except DNSFailure as exc:
            raise ValueError(
                f"Could not resolve target host '{parsed.hostname}' — DNS lookup failed after 3 attempts "
                f"({exc}). Check the hostname or retry in a few seconds."
            ) from exc
        if not public:
            self.record_blocked(url, "private_target")
            raise ValueError(
                f"Target host '{parsed.hostname}' resolves to a private, loopback or reserved address; "
                "blocked by SSRF protection."
            )
        return url

    async def allow_request(self, url: str) -> bool:
        scheme = url_scheme(url)
        if scheme in BLOCKED_URL_SCHEMES or scheme not in ALLOWED_REQUEST_SCHEMES:
            self.record_blocked(url, "blocked_scheme")
            return False
        parsed = urlparse(url)
        if not parsed.hostname:
            self.record_blocked(url, "missing_host")
            return False
        if parsed.username or parsed.password:
            self.record_blocked(url, "url_credentials")
            return False
        if self.allow_private:
            return True
        # Every routed request re-resolves the host instead of trusting the
        # allowlist cache; combined with the host firewall this blocks DNS
        # rebinding from public to metadata/RFC1918 addresses.
        try:
            ips = await asyncio.get_running_loop().run_in_executor(None, _resolve, parsed.hostname.strip().lower())
        except DNSFailure:
            # Unresolvable host is a failed fetch, not an SSRF/private-host attempt.
            self.record_blocked(url, "dns_unresolved")
            return False
        allowed = bool(ips) and all(_ip_is_public(ip) for ip in ips)
        if not allowed:
            self._denied.add(parsed.hostname)
            self.record_blocked(url, "private_host")
        return allowed


def sign_oauth_state(secret: str, ttl_sec: float = 600.0) -> str:
    """HMAC-signed CSRF state for OAuth flows: nonce + expiry, stateless verify."""
    nonce = secrets.token_urlsafe(18)
    expires = int(time.time() + ttl_sec)
    payload = f"{nonce}|{expires}"
    signature = hmac.new(secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload}|{signature}"


def verify_oauth_state(state: str, secret: str) -> bool:
    try:
        nonce, expires, signature = (state or "").split("|")
        if int(expires) < time.time():
            return False
        expected = hmac.new(
            secret.encode("utf-8"), f"{nonce}|{expires}".encode(), hashlib.sha256
        ).hexdigest()
        return hmac.compare_digest(expected, signature.strip())
    except (ValueError, TypeError):
        return False


def verify_github_signature(body: bytes, signature: str | None, secret: str | None) -> bool:
    """Validate GitHub's X-Hub-Signature-256 HMAC for a raw webhook body."""
    if not secret:
        return False
    if not signature or not signature.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(secret.encode("utf-8"), body or b"", hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature.strip())


async def require_api_key(request: Request) -> object:
    """FastAPI dependency: resolves the workspace behind X-API-Key."""
    from datetime import UTC, datetime

    from sqlalchemy import select

    from .db import get_session
    from .models import ApiKey, Workspace

    raw = request.headers.get("x-api-key", "").strip()
    if not raw:
        auth = request.headers.get("authorization", "")
        if auth.lower().startswith("bearer "):
            raw = auth[7:].strip()
    if not raw:
        raise HTTPException(status_code=401, detail="Missing X-API-Key header")

    async with get_session() as session:
        row = (
            await session.execute(
                select(ApiKey, Workspace)
                .join(Workspace, ApiKey.workspace_id == Workspace.id)
                .where(ApiKey.key_hash == hash_api_key(raw))
            )
        ).first()
        if row is None:
            raise HTTPException(status_code=401, detail="Invalid API key")
        key, workspace = row
        if key.revoked:
            raise HTTPException(status_code=401, detail="API key revoked")
        key.last_used_at = datetime.now(UTC)
        await session.commit()
        session.expunge(workspace)
    request.state.workspace_id = str(workspace.id)
    return workspace
