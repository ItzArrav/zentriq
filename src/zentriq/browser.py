"""Playwright browser lifecycle with per-request SSRF enforcement."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from urllib.parse import urlparse

from playwright.async_api import Browser, BrowserContext, Page, async_playwright

from .config import get_settings
from .security import SSRFGuard, is_blocked_url_scheme

BLOCKED_RESOURCE_TYPES = {"media"}


@dataclass
class Telemetry:
    console_errors: list[str] = field(default_factory=list)
    page_errors: list[str] = field(default_factory=list)
    failed_requests: list[str] = field(default_factory=list)
    server_errors: list[str] = field(default_factory=list)
    blocked_requests: list[str] = field(default_factory=list)
    slow_requests: list[dict] = field(default_factory=list)
    request_count: int = 0
    _starts: dict[int, float] = field(default_factory=dict, repr=False)

    def reset(self) -> None:
        self.console_errors.clear()
        self.page_errors.clear()
        self.failed_requests.clear()
        self.server_errors.clear()
        self.blocked_requests.clear()
        self.slow_requests.clear()
        self.request_count = 0
        self._starts.clear()

    def attach(self, page: Page) -> None:
        page.on("console", self._on_console)
        page.on("pageerror", self._on_pageerror)
        page.on("response", self._on_response)
        page.on("request", self._on_request)

    def detach(self, page: Page) -> None:
        page.remove_listener("console", self._on_console)
        page.remove_listener("pageerror", self._on_pageerror)
        page.remove_listener("response", self._on_response)
        page.remove_listener("request", self._on_request)

    def _on_console(self, msg) -> None:  # noqa: ANN001
        if msg.type == "error":
            self.console_errors.append(msg.text[:500])

    def _on_pageerror(self, err: Exception) -> None:
        self.page_errors.append(str(err)[:500])

    def _on_request(self, request) -> None:  # noqa: ANN001
        self.request_count += 1
        self._starts[id(request)] = time.perf_counter()

    def _on_response(self, response) -> None:  # noqa: ANN001
        status = response.status
        if status >= 400:
            self.failed_requests.append(f"{status} {response.url[:200]}")
        if status >= 500:
            self.server_errors.append(f"{status} {response.url[:200]}")
        request = getattr(response, "request", None)
        started = self._starts.pop(id(request), None) if request is not None else None
        if started is not None:
            duration_ms = int((time.perf_counter() - started) * 1000)
            if duration_ms >= 1000:
                self.slow_requests.append(
                    {
                        "method": getattr(request, "method", "") or "",
                        "url": (response.url or "")[:200],
                        "status": status,
                        "duration_ms": duration_ms,
                    }
                )
                if len(self.slow_requests) > 20:
                    self.slow_requests.pop(0)

    def as_dict(self) -> dict:
        def uniq(items: list[str], limit: int = 15) -> list[str]:
            seen: list[str] = []
            for item in items:
                if item not in seen:
                    seen.append(item)
            return seen[:limit]

        return {
            "console_errors": uniq(self.console_errors),
            "page_errors": uniq(self.page_errors),
            "failed_requests": uniq(self.failed_requests, 20),
            "server_errors": uniq(self.server_errors),
            "blocked_requests": uniq(self.blocked_requests),
            "slow_requests": self.slow_requests[:20],
            "request_count": self.request_count,
        }


class BrowserSession:
    """One Chromium instance per audit run; pages share the guarded context."""

    def __init__(self, guard: SSRFGuard, headless: bool = True, mobile: bool = False,
                 headers: dict[str, str] | None = None, cookies: dict[str, str] | None = None,
                 base_url: str = "", viewport: dict | None = None,
                 user_agent: str | None = None) -> None:
        self.guard = guard
        self.headless = headless
        self.mobile = mobile
        self.headers = headers or {}
        self.cookies = cookies or {}
        self.base_url = base_url
        self.viewport = viewport
        self.user_agent_override = user_agent
        self._origin = urlparse(base_url).netloc if base_url else ""
        self._pw = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None

    def _browser_args(self) -> list[str]:
        settings = get_settings()
        memory_mb = max(256, int(settings.zentriq_browser_memory_mb or 1024))
        # Cap the renderer V8 heap per browser context (the container also has a
        # hard memory limit) and disable background services that widen egress.
        heap_mb = max(192, min(memory_mb, int(memory_mb * 0.5)))
        return [
            "--disable-dev-shm-usage",
            "--no-sandbox",
            "--disable-gpu",
            "--disable-extensions",
            "--disable-background-networking",
            "--disable-sync",
            "--metrics-recording-only",
            "--no-first-run",
            f"--js-flags=--max-old-space-size={heap_mb}",
        ]

    async def _new_context(self) -> BrowserContext:
        if self._browser is None:
            raise RuntimeError("BrowserSession.start() must be awaited first")
        viewport = (
            self.viewport
            if self.mobile and self.viewport
            else ({"width": 390, "height": 844} if self.mobile else {"width": 1366, "height": 800})
        )
        user_agent = (
            self.user_agent_override
            if (self.mobile and self.user_agent_override)
            else (
                "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
                "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1 Zentriq/0.1"
                if self.mobile
                else "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/124.0 Safari/537.36 Zentriq/0.1"
            )
        )
        context = await self._browser.new_context(
            viewport=viewport,
            user_agent=user_agent,
            is_mobile=self.mobile,
            has_touch=self.mobile,
            ignore_https_errors=True,
        )
        if self.cookies and self.base_url:
            await context.add_cookies(
                [{"name": k, "value": v, "url": self.base_url} for k, v in self.cookies.items()]
            )
        context.set_default_timeout(9000)
        context.set_default_navigation_timeout(25000)
        await context.route("**/*", self._route)
        if hasattr(context, "route_web_socket"):
            try:
                await context.route_web_socket("**/*", self._route_web_socket)
            except Exception:
                pass
        return context

    async def start(self) -> None:
        self._pw = await async_playwright().start()
        self._browser = await self._pw.chromium.launch(headless=self.headless, args=self._browser_args())
        self._context = await self._new_context()

    async def recover(self) -> bool:
        """Rebuild the browser context (or full browser) after a page crash."""
        try:
            if self._context is not None:
                try:
                    await self._context.close()
                except Exception:
                    pass
                self._context = None
            if self._browser is None or not self._browser.is_connected():
                try:
                    if self._browser is not None:
                        await self._browser.close()
                except Exception:
                    pass
                if self._pw is None:
                    self._pw = await async_playwright().start()
                self._browser = await self._pw.chromium.launch(headless=self.headless, args=self._browser_args())
            self._context = await self._new_context()
            return True
        except Exception:  # noqa: BLE001 - last resort: full restart
            try:
                await self.close()
                await self.start()
                return True
            except Exception:  # noqa: BLE001
                return False

    async def _route(self, route) -> None:  # noqa: ANN001
        request = route.request
        url = request.url
        if request.resource_type in BLOCKED_RESOURCE_TYPES:
            self.guard.record_blocked(url, "blocked_resource_type")
            await route.abort()
            return
        if is_blocked_url_scheme(url):
            self.guard.record_blocked(url, "blocked_scheme")
            await route.abort("blockedbyclient")
            return
        try:
            allowed = await self.guard.allow_request(url)
        except Exception:
            self.guard.record_blocked(url, "guard_error")
            allowed = False
        if allowed:
            headers = None
            if self.headers and self._origin and urlparse(url).netloc == self._origin:
                headers = {**request.headers, **{k.lower(): v for k, v in self.headers.items()}}
            await route.continue_(headers=headers)
        else:
            await route.abort("blockedbyclient")

    async def _route_web_socket(self, ws) -> None:  # noqa: ANN001
        try:
            if is_blocked_url_scheme(ws.url) or not await self.guard.allow_request(ws.url):
                self.guard.record_blocked(ws.url, "blocked_websocket")
                try:
                    await ws.close()
                except Exception:
                    pass
                return
            ws.connect_to_server()
        except Exception:
            self.guard.record_blocked(getattr(ws, "url", ""), "websocket_guard_error")
            try:
                await ws.close()
            except Exception:
                pass

    async def new_page(self) -> Page:
        if self._context is None:
            raise RuntimeError("BrowserSession.start() must be awaited first")
        return await self._context.new_page()

    async def close(self) -> None:
        try:
            if self._browser is not None:
                await self._browser.close()
        finally:
            if self._pw is not None:
                await self._pw.stop()
            self._browser = None
            self._context = None
            self._pw = None

    async def __aenter__(self) -> BrowserSession:
        await self.start()
        return self

    async def __aexit__(self, *exc) -> None:
        await self.close()
