"""Deterministic Playwright actions. One attempt per call; the graph owns retries."""

from __future__ import annotations

import asyncio
import re
from pathlib import Path
from urllib.parse import urlparse

from playwright.async_api import Locator, Page

from .browser import Telemetry
from .schemas import CaseTelemetry, MobileMetrics, TestCase
from .security import is_safe_label

MAX_CASE_SECONDS = 45.0
AXE_PATH = Path(__file__).resolve().parent / "vendor" / "axe.min.js"

DEFAULT_MOBILE_VIEWPORT = {"width": 390, "height": 844}


def resolve_viewport(viewport: dict | None) -> dict[str, int]:
    """Return a concrete viewport from an optional device preset."""
    try:
        width = int((viewport or {}).get("width") or DEFAULT_MOBILE_VIEWPORT["width"])
        height = int((viewport or {}).get("height") or DEFAULT_MOBILE_VIEWPORT["height"])
    except (TypeError, ValueError):
        width, height = DEFAULT_MOBILE_VIEWPORT["width"], DEFAULT_MOBILE_VIEWPORT["height"]
    return {"width": max(200, min(width, 4000)), "height": max(200, min(height, 5000))}


MOBILE_JS = """
() => {
  const visible = (el) => {
    const style = window.getComputedStyle(el);
    if (!style || style.display === 'none' || style.visibility === 'hidden' || style.opacity === '0') return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  };
  const nodes = Array.from(document.querySelectorAll(
    'a[href], button, input, select, textarea, [role="button"]'
  )).filter(visible);
  const small = nodes.filter((el) => {
    const r = el.getBoundingClientRect();
    return r.width < 44 || r.height < 44;
  });
  return {
    scrollWidth: document.documentElement.scrollWidth,
    innerWidth: window.innerWidth,
    targets: nodes.length,
    small: small.length,
    samples: small.slice(0, 5).map((el) => (
      el.getAttribute('aria-label') || el.innerText || el.tagName
    ).trim().slice(0, 40))
  };
}
"""

A11Y_JS = """
() => {
  const visible = (el) => {
    const r = el.getBoundingClientRect();
    const s = getComputedStyle(el);
    return r.width > 1 && r.height > 1 && s.visibility !== 'hidden' && s.display !== 'none';
  };
  const name = (el) => {
    const aria = el.getAttribute('aria-label');
    if (aria) return aria.trim();
    const lb = el.getAttribute('aria-labelledby');
    if (lb) { const r = document.getElementById(lb); if (r && r.innerText.trim()) return r.innerText.trim(); }
    if (el.id) { const l = document.querySelector(`label[for="${CSS.escape(el.id)}"]`); if (l && l.innerText.trim()) return l.innerText.trim(); }
    if (el.getAttribute('placeholder')) return el.getAttribute('placeholder');
    const txt = (el.innerText || '').trim();
    if (txt) return txt;
    return (el.getAttribute('value') || '').trim();
  };
  const controls = Array.from(document.querySelectorAll('a[href],button,input,select,textarea,[role="button"]')).filter(visible);
  const unnamed = controls.filter((el) => !name(el));
  return {
    controls: controls.length,
    unnamed: unnamed.length,
    unnamed_tags: unnamed.slice(0, 6).map((el) => el.tagName.toLowerCase()),
    h1: document.querySelectorAll('h1').length,
    images_missing_alt: Array.from(document.images || []).filter((i) => !i.getAttribute('alt')).length,
    lang: document.documentElement.getAttribute('lang') || ''
  };
}
"""


class GuardrailBlocked(RuntimeError):
    pass


class TargetNotFound(RuntimeError):
    pass


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")[:40] or "case"


async def _first_visible(locator: Locator) -> Locator | None:
    try:
        count = await locator.count()
    except Exception:
        return None
    for i in range(min(count, 6)):
        candidate = locator.nth(i)
        try:
            if await candidate.is_visible():
                return candidate
        except Exception:
            continue
    return None


async def _resolve_in(scope, strategy: str, target: str) -> Locator | None:
    target = (target or "").strip()
    if not target:
        return None
    try:
        if strategy == "test_id":
            found = await _first_visible(scope.get_by_test_id(target))
            if found is not None:
                return found
            for selector in (f'[data-test="{target}"]', f'[data-testid="{target}"]'):
                found = await _first_visible(scope.locator(selector))
                if found is not None:
                    return found
            return None
        if strategy == "label":
            return await _first_visible(scope.get_by_label(target, exact=False))
        if strategy == "placeholder":
            return await _first_visible(scope.get_by_placeholder(target, exact=False))
        if strategy == "text":
            return await _first_visible(scope.get_by_text(target, exact=False))
        if strategy == "role":
            for role in ("button", "link", "tab", "checkbox", "radio", "menuitem", "textbox", "combobox"):
                found = await _first_visible(scope.get_by_role(role, name=target, exact=False))
                if found is not None:
                    return found
        if strategy == "css":
            return await _first_visible(scope.locator(target))
    except Exception:
        return None
    return None


async def resolve_locator(page: Page, strategy: str, target: str) -> Locator | None:
    found = await _resolve_in(page, strategy, target)
    if found is not None:
        return found
    try:
        frames = page.frames
    except Exception:  # noqa: BLE001
        return None
    for frame in frames:
        if frame == page.main_frame:
            continue
        try:
            found = await _resolve_in(frame, strategy, target)
            if found is not None:
                return found
        except Exception:  # noqa: BLE001
            continue
    return None


async def live_elements(page: Page) -> list[dict]:
    from .crawler import PRUNE_JS

    try:
        snap = await page.evaluate(PRUNE_JS, {"maxElements": 80})
        return snap.get("elements", [])
    except Exception:
        return []


async def screenshot(page: Page, path: Path) -> str:
    try:
        await page.screenshot(path=str(path), full_page=True)
        return str(path)
    except Exception:
        return ""


async def goto(page: Page, url: str) -> None:
    await page.goto(url, wait_until="domcontentloaded", timeout=30000)
    try:
        await page.wait_for_load_state("networkidle", timeout=3000)
    except Exception:
        pass


async def _perform(page: Page, tc: TestCase, base_url: str, telemetry: Telemetry, viewport: dict | None = None) -> str:
    if tc.action_type == "smoke_check":
        title = await page.title()
        url = page.url
        if not url.startswith(("http://", "https://")):
            raise AssertionError(f"Page did not load a web URL (got '{url}')")
        if not title.strip():
            raise AssertionError("Page title is empty")
        if telemetry.page_errors:
            raise AssertionError(f"Uncaught page error: {telemetry.page_errors[0]}")
        if telemetry.server_errors:
            raise AssertionError(f"HTTP 5xx on load: {telemetry.server_errors[0]}")
        return f"Loaded '{title}' at {url} with 0 page errors and 0 5xx responses."

    if tc.action_type == "verify_error_handling":
        target = tc.target_locator.strip() or base_url
        await goto(page, target)
        await page.wait_for_timeout(600)
        if telemetry.server_errors:
            raise AssertionError(f"5xx reproduced: {telemetry.server_errors[0]}")
        if telemetry.page_errors:
            raise AssertionError(f"Page error reproduced: {telemetry.page_errors[0]}")
        return (
            f"Reloaded {target} cleanly (0 page errors, 0 5xx; "
            f"{len(telemetry.console_errors)} console errors, {telemetry.request_count} requests)."
        )

    if tc.action_type == "mobile_check":
        original = page.viewport_size
        vp = resolve_viewport(viewport)
        label = f"{vp['width']}x{vp['height']}"
        await page.set_viewport_size(vp)
        await page.wait_for_timeout(700)
        metrics = await page.evaluate(MOBILE_JS)
        overflow = metrics["scrollWidth"] - metrics["innerWidth"]
        tc.mobile = MobileMetrics(
            viewport=vp,
            scroll_width=int(metrics["scrollWidth"]),
            inner_width=int(metrics["innerWidth"]),
            overflow_px=max(0, int(overflow)),
            tap_targets=int(metrics["targets"]),
            small_targets=int(metrics["small"]),
            samples=[str(sample) for sample in metrics.get("samples", [])],
        )
        if original:
            await page.set_viewport_size(original)
        problems: list[str] = []
        if overflow > 2:
            problems.append(f"horizontal overflow of {overflow}px")
        if metrics["small"]:
            samples = ", ".join(metrics["samples"])[:120]
            problems.append(f"{metrics['small']} tap targets under 44px ({samples})")
        if problems:
            raise AssertionError("Mobile findings: " + "; ".join(problems))
        return (
            f"No horizontal overflow and {metrics['targets']} tap targets meet 44px "
            f"at {label}."
        )

    if tc.action_type == "viewport_check":
        original = page.viewport_size
        vp = resolve_viewport(viewport)
        label = f"{vp['width']}x{vp['height']}"
        await page.set_viewport_size(vp)
        await page.wait_for_timeout(700)
        metrics = await page.evaluate(
            "() => ({ scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth })"
        )
        overflow = metrics["scrollWidth"] - metrics["innerWidth"]
        tc.mobile = MobileMetrics(
            viewport=vp,
            scroll_width=int(metrics["scrollWidth"]),
            inner_width=int(metrics["innerWidth"]),
            overflow_px=max(0, int(overflow)),
        )
        if original:
            await page.set_viewport_size(original)
        if overflow > 2:
            raise AssertionError(
                f"Horizontal overflow of {overflow}px at {vp['width']}px viewport "
                f"(scrollWidth={metrics['scrollWidth']}, innerWidth={metrics['innerWidth']})"
            )
        return f"No horizontal overflow at {label} (scrollWidth={metrics['scrollWidth']})."

    if tc.action_type == "accessibility_check":
        metrics = await page.evaluate(A11Y_JS)
        problems = []
        if metrics["unnamed"]:
            problems.append(f"{metrics['unnamed']} unnamed controls {metrics['unnamed_tags']}")
        if metrics["h1"] == 0:
            problems.append("no H1 element")
        if metrics["images_missing_alt"]:
            problems.append(f"{metrics['images_missing_alt']} images missing alt")

        axe = None
        if AXE_PATH.exists():
            try:
                await page.add_script_tag(path=str(AXE_PATH))
                axe = await page.evaluate(
                    "async () => {"
                    " const r = await axe.run(document, { runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa'] } });"
                    " return { violations: r.violations.map(v => ({ id: v.id, impact: v.impact, nodes: v.nodes.length })),"
                    " passes: r.passes.length }; }"
                )
            except Exception:  # noqa: BLE001 - axe is advisory; heuristics still run
                axe = None
        serious = []
        if axe:
            serious = [v for v in axe["violations"] if v.get("impact") in ("serious", "critical")]
        if serious:
            ids = ", ".join(f"{v['id']} x{v['nodes']}" for v in serious[:4])
            problems.append(f"{len(serious)} serious axe violations ({ids})")

        if problems:
            raise AssertionError("Accessibility findings: " + "; ".join(problems))
        axe_note = (
            f" axe: {len(axe['violations'])} violations, {axe['passes']} rules passed."
            if axe
            else ""
        )
        return (
            f"No accessibility findings ({metrics['controls']} controls named, H1={metrics['h1']}, "
            f"lang='{metrics['lang']}').{axe_note}"
        )

    if tc.locator_strategy == "url" and tc.target_locator.startswith(("http://", "https://")):
        if urlparse(tc.target_locator).netloc != urlparse(base_url).netloc:
            raise GuardrailBlocked(
                "Cross-page navigation is limited to the target origin; "
                f"'{tc.target_locator}' is a different host."
            )
        await goto(page, tc.target_locator)
        await page.wait_for_timeout(600)
        if telemetry.server_errors:
            raise AssertionError(f"HTTP 5xx on cross-page load: {telemetry.server_errors[0]}")
        if telemetry.page_errors:
            raise AssertionError(f"Uncaught page error on cross-page load: {telemetry.page_errors[0]}")
        title = (await page.title())[:80]
        return f"Cross-page load '{title}' at {page.url} with 0 page errors and 0 5xx responses."

    if not is_safe_label(tc.target_locator, tc.title):
        raise GuardrailBlocked(
            "Destructive/irreversible action blocked by Zentriq guardrails "
            "(delete/remove/logout/checkout/purchase/pay). Requires manual execution."
        )

    locator = await resolve_locator(page, tc.locator_strategy, tc.target_locator)
    if locator is None:
        raise TargetNotFound(f"Locator '{tc.target_locator}' ({tc.locator_strategy}) not visible")

    tag = await locator.evaluate("el => el.tagName.toLowerCase()")
    url_before = page.url

    if tc.action_type in ("fill_and_submit", "fill_only"):
        value = (tc.test_data or "")[:300]
        if tag == "input":
            input_type = (await locator.get_attribute("type") or "").lower()
            if input_type == "file":
                import tempfile

                suffix = ".txt"
                handle = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
                handle.write((tc.test_data or "Zentriq upload fixture").encode("utf-8"))
                handle.close()
                await locator.set_input_files(handle.name, timeout=7000)
                return f"Uploaded a generated fixture to '{tc.target_locator}'."
        if tag == "select":
            try:
                options = await locator.locator("option").count()
                await locator.select_option(index=1 if options > 1 else 0)
            except Exception:
                await locator.select_option(index=0)
        elif (await locator.get_attribute("type") or "") in ("checkbox", "radio"):
            await locator.check(timeout=5000)
        else:
            await locator.fill(value, timeout=7000)
        if tc.action_type == "fill_and_submit":
            await locator.press("Enter")
        await page.wait_for_timeout(900)
        return (
            f"Entered {value!r} into '{tc.target_locator}'"
            + (" and submitted with Enter." if tc.action_type == "fill_and_submit" else ".")
        )

    pages_before = len(page.context.pages)
    nav_requests: list[str] = []

    def _on_request(request) -> None:  # noqa: ANN001
        try:
            if request.is_navigation_request() and request.frame == page.main_frame:
                nav_requests.append(request.url)
        except Exception:
            pass

    page.on("request", _on_request)
    try:
        await locator.click(timeout=7000, no_wait_after=True)
        try:
            await page.wait_for_load_state("domcontentloaded", timeout=7000)
        except Exception:
            pass
        await page.wait_for_timeout(500)

        if tc.action_type == "verify_navigation":
            for _ in range(10):
                pages_after = page.context.pages
                if len(pages_after) > pages_before or page.url != url_before or nav_requests:
                    break
                await page.wait_for_timeout(400)
            pages_after = page.context.pages
            if len(pages_after) > pages_before:
                new_page = pages_after[-1]
                try:
                    await new_page.wait_for_load_state("domcontentloaded", timeout=10000)
                except Exception:
                    pass
                new_url = new_page.url
                await new_page.close()
                return f"Navigation opened '{tc.target_locator}' in a new tab at {new_url}."
            if page.url != url_before:
                return f"Navigated from {url_before} to {page.url}."
            initiated = [u for u in nav_requests if u != url_before]
            if initiated:
                return (
                    f"Navigation initiated from {url_before} to {initiated[-1]} "
                    "(destination did not finish loading inside the assertion window)."
                )
            raise AssertionError(
                f"URL did not change after clicking '{tc.target_locator}' (stayed at {url_before})"
            )

        return f"Clicked '{tc.target_locator}' (URL {url_before} -> {page.url})."
    finally:
        page.remove_listener("request", _on_request)


class AttemptResult:
    __slots__ = ("status", "actual", "error", "telemetry")

    def __init__(
        self,
        status: str,
        actual: str = "",
        error: str = "",
        telemetry: CaseTelemetry | None = None,
    ) -> None:
        self.status = status  # PASS | BLOCKED | ERROR
        self.actual = actual
        self.error = error
        self.telemetry = telemetry or CaseTelemetry()


def _case_telemetry(telemetry: Telemetry) -> CaseTelemetry:
    data = telemetry.as_dict()
    return CaseTelemetry(captured=True, **data)


async def attempt_case(
    page: Page,
    tc: TestCase,
    *,
    base_url: str,
    viewport: dict | None = None,
) -> AttemptResult:
    """A single execution attempt. Never raises; returns a structured result.

    Every case starts from a fresh load of the target URL so cases are atomic and
    load-time telemetry (console/page/5xx) is attributed to the smoke check.
    """
    telemetry = Telemetry()
    telemetry.attach(page)
    try:
        start_url = base_url
        if tc.route and base_url:
            try:
                if urlparse(tc.route).netloc == urlparse(base_url).netloc:
                    start_url = tc.route
            except Exception:
                pass
        if start_url:
            await goto(page, start_url)
        actual = await asyncio.wait_for(
            _perform(page, tc, base_url, telemetry, viewport=viewport), timeout=MAX_CASE_SECONDS
        )
        return AttemptResult("PASS", actual=actual, telemetry=_case_telemetry(telemetry))
    except TimeoutError:
        return AttemptResult(
            "ERROR",
            error=f"Case timed out after {MAX_CASE_SECONDS:.0f}s",
            telemetry=_case_telemetry(telemetry),
        )
    except GuardrailBlocked as exc:
        return AttemptResult("BLOCKED", error=str(exc), telemetry=_case_telemetry(telemetry))
    except Exception as exc:  # noqa: BLE001
        return AttemptResult(
            "ERROR",
            error=f"{type(exc).__name__}: {exc}",
            telemetry=_case_telemetry(telemetry),
        )
    finally:
        telemetry.detach(page)


async def capture_case(
    page: Page,
    tc: TestCase,
    *,
    shots_dir: Path,
    mobile: bool = False,
    viewport: dict | None = None,
) -> None:
    """Capture the current page for a completed case. Never invents evidence."""
    if tc.screenshot_path:
        return
    path = shots_dir / f"{_slug(tc.id)}.png"
    original = page.viewport_size if mobile else None
    try:
        if mobile:
            await page.set_viewport_size(resolve_viewport(viewport))
            await page.wait_for_timeout(150)
        await screenshot(page, path)
        if path.exists():
            tc.screenshot_path = path.name
    except Exception:  # noqa: BLE001
        return
    finally:
        if original:
            try:
                await page.set_viewport_size(original)
            except Exception:  # noqa: BLE001
                pass


async def finalize_failure(
    page: Page,
    tc: TestCase,
    *,
    shots_dir: Path,
    message: str,
) -> None:
    tc.status = "FAIL"
    tc.actual_result = message[:1500]
    shot_path = shots_dir / f"{_slug(tc.id)}.png"
    await screenshot(page, shot_path)
    if shot_path.exists():
        tc.screenshot_path = shot_path.name
