"""Semantic DOM pruning, telemetry capture and frontend testability signals.

The pruner extracts only interactive/structural elements, which keeps the LLM
payload small (typically >80% fewer tokens than raw `page.content()`).
"""

from __future__ import annotations

import time
from urllib.parse import urljoin, urlparse

from .browser import BrowserSession, Telemetry
from .config import get_settings

PRUNE_JS = """
(args) => {
  const maxElements = args.maxElements;
  const isVisible = (el) => {
    const style = window.getComputedStyle(el);
    if (!style || style.display === 'none' || style.visibility === 'hidden' || style.opacity === '0') return false;
    const r = el.getBoundingClientRect();
    return r.width > 1 && r.height > 1;
  };
  const labelFor = (el) => {
    if (el.id) {
      const l = document.querySelector(`label[for="${CSS.escape(el.id)}"]`);
      if (l && l.innerText) return l.innerText.trim().slice(0, 80);
    }
    const wrap = el.closest('label');
    if (wrap && wrap.innerText) return wrap.innerText.trim().slice(0, 80);
    return '';
  };
  const accessibleName = (el) => {
    const aria = el.getAttribute('aria-label');
    if (aria) return aria.trim().slice(0, 80);
    const labelledby = el.getAttribute('aria-labelledby');
    if (labelledby) {
      const ref = document.getElementById(labelledby);
      if (ref && ref.innerText) return ref.innerText.trim().slice(0, 80);
    }
    const lbl = labelFor(el);
    if (lbl) return lbl;
    const ph = el.getAttribute('placeholder');
    if (ph) return ph.trim().slice(0, 80);
    const txt = (el.innerText || '').trim();
    if (txt) return txt.slice(0, 80);
    const val = (el.getAttribute('value') || '').trim();
    if (val) return val.slice(0, 80);
    return (el.getAttribute('title') || el.getAttribute('name') || el.id || '').slice(0, 80);
  };

  const nodes = Array.from(document.querySelectorAll(
    'a[href], button, input, select, textarea, [role="button"], [role="link"], [role="tab"], h1, h2, h3'
  )).filter(isVisible);

  const elements = [];
  for (const el of nodes.slice(0, maxElements)) {
    const tag = el.tagName.toLowerCase();
    elements.push({
      idx: elements.length,
      tag,
      role: el.getAttribute('role') || '',
      type: el.getAttribute('type') || '',
      name: accessibleName(el),
      label: labelFor(el),
      text: (el.innerText || '').trim().replace(/\\s+/g, ' ').slice(0, 100),
      href: el.getAttribute('href') || '',
      test_id: el.getAttribute('data-testid') || '',
      element_id: el.id || '',
      placeholder: el.getAttribute('placeholder') || '',
      disabled: !!el.disabled,
      required: !!el.required,
      maxlength: el.getAttribute('maxlength') || ''
    });
  }

  const interactive = nodes.filter((el) => ['a', 'button', 'input', 'select', 'textarea'].includes(el.tagName.toLowerCase()) || el.getAttribute('role') === 'button');
  const unnamed = interactive.filter((el) => !accessibleName(el));
  const testIds = interactive.filter((el) => el.getAttribute('data-testid'));
  const nameCounts = {};
  interactive.forEach((el) => {
    const n = accessibleName(el).toLowerCase();
    if (!n) return;
    nameCounts[n] = (nameCounts[n] || 0) + 1;
  });
  const duplicates = Object.entries(nameCounts).filter(([, c]) => c > 1).map(([n, c]) => `${n} x${c}`);
  const imgs = Array.from(document.images || []);
  const imgsNoAlt = imgs.filter((img) => !img.getAttribute('alt')).length;
  const meta = (name) => (document.querySelector(`meta[name="${name}"]`) || {}).content || '';
  const og = (name) => (document.querySelector(`meta[property="${name}"]`) || {}).content || '';
  const canonicalEl = document.querySelector('link[rel="canonical"]');
  const nav = performance.getEntriesByType('navigation')[0] || {};
  const resources = Array.from(performance.getEntriesByType('resource') || []);
  const transferBytes = resources.reduce((sum, r) => sum + (r.transferSize || 0), 0) + (nav.transferSize || 0);
  const perf = window.__zqPerf || {};
  const mixed = window.location.protocol === 'https:'
    ? resources.map((r) => r.name).filter((u) => String(u).startsWith('http://')).slice(0, 10)
    : [];
  const unsafeBlank = Array.from(document.querySelectorAll('a[target="_blank"]')).filter((a) => {
    const rel = (a.getAttribute('rel') || '').toLowerCase();
    return !rel.includes('noopener') && !rel.includes('noreferrer');
  }).length;
  const h1s = Array.from(document.querySelectorAll('h1'));
  const forms = Array.from(document.forms || []);

  return {
    url: window.location.href,
    title: document.title,
    lang: document.documentElement.getAttribute('lang') || '',
    elements,
    meta_description: meta('description'),
    canonical: canonicalEl ? canonicalEl.href : '',
    robots: meta('robots'),
    og_title: og('og:title'),
    og_description: og('og:description'),
    images_count: imgs.length,
    h1_texts: h1s.slice(0, 3).map((el) => (el.innerText || '').trim().slice(0, 80)),
    forms_count: forms.length,
    mixed_content: mixed,
    external_blank_unsafe: unsafeBlank,
    performance: {
      lcp_ms: perf.lcp_ms ?? null,
      cls: perf.cls ?? null,
      resource_count: resources.length,
      transfer_bytes: Math.round(transferBytes),
      navigation: {
        ttfb_ms: nav.responseStart ? Math.round(nav.responseStart) : null,
        dcl_ms: nav.domContentLoadedEventEnd ? Math.round(nav.domContentLoadedEventEnd) : null,
        load_ms: nav.loadEventEnd ? Math.round(nav.loadEventEnd) : null
      }
    },
    a11y: {
      interactive_count: interactive.length,
      unnamed_controls: unnamed.length,
      unnamed_samples: unnamed.slice(0, 5).map((el) => el.tagName.toLowerCase()),
      duplicate_names: duplicates.slice(0, 5),
      h1_count: h1s.length,
      images_missing_alt: imgsNoAlt,
      has_viewport_meta: !!document.querySelector('meta[name="viewport"]'),
      has_skip_link: !!document.querySelector('a[href^="#"]'),
      testid_coverage: interactive.length ? Math.round((testIds.length / interactive.length) * 100) : 0
    }
  };
}
"""


PERF_INIT_JS = """
try {
  window.__zqPerf = { lcp_ms: null, cls: null };
  try {
    new PerformanceObserver((list) => {
      for (const entry of list.getEntries()) {
        window.__zqPerf.lcp_ms = Math.round(entry.startTime);
      }
    }).observe({ type: 'largest-contentful-paint', buffered: true });
  } catch (e) {}
  try {
    let cls = 0;
    new PerformanceObserver((list) => {
      for (const entry of list.getEntries()) {
        if (!entry.hadRecentInput) cls += entry.value || 0;
      }
      window.__zqPerf.cls = Math.round(cls * 1000) / 1000;
    }).observe({ type: 'layout-shift', buffered: true });
  } catch (e) {}
} catch (e) {}
"""

SECURITY_HEADERS = (
    "strict-transport-security",
    "content-security-policy",
    "x-content-type-options",
    "referrer-policy",
    "permissions-policy",
    "x-frame-options",
)


async def capture_snapshot(session: BrowserSession, url: str, shot_path=None) -> dict:  # noqa: ANN001
    """Load the URL once, extract a pruned DOM plus console/network telemetry."""
    settings = get_settings()
    telemetry = Telemetry()
    page = await session.new_page()
    telemetry.attach(page)
    try:
        await page.add_init_script(PERF_INIT_JS)
    except Exception:
        pass
    started = time.perf_counter()
    try:
        response = await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        try:
            await page.wait_for_load_state("networkidle", timeout=4000)
        except Exception:
            pass
        await page.wait_for_timeout(700)
        snapshot = await page.evaluate(PRUNE_JS, {"maxElements": settings.zentriq_max_elements})
        snapshot["load_ms"] = int((time.perf_counter() - started) * 1000)
        snapshot["status_code"] = response.status if response is not None else None
        response_headers = response.headers if response is not None else {}
        snapshot["response_headers"] = {
            name: response_headers.get(name) for name in SECURITY_HEADERS if response_headers.get(name)
        }
        snapshot["final_url"] = page.url
        snapshot["https"] = page.url.startswith("https://")
        snapshot.update(telemetry.as_dict())
        blocked = list(snapshot.get("blocked_requests") or [])
        for item in getattr(session.guard, "blocked", [])[-10:]:
            label = f"{item.get('reason', 'blocked')} {item.get('url', '')}".strip()
            if label and label not in blocked:
                blocked.append(label[:220])
        snapshot["blocked_requests"] = blocked[:20]
        if shot_path is not None:
            try:
                await page.screenshot(path=str(shot_path), full_page=True)
                snapshot["landing_screenshot"] = str(shot_path)
            except Exception:
                pass
        return snapshot
    finally:
        telemetry.detach(page)
        await page.close()


SKIP_LINK_PARTS = ("logout", "signout", "sign-out", "delete", "remove", "unsubscribe")
SKIP_EXTENSIONS = (".pdf", ".png", ".jpg", ".jpeg", ".svg", ".zip", ".mp4", ".webp", ".css", ".js")


def _canonical(link: str) -> str:
    parsed = urlparse(link)
    path = parsed.path.rstrip("/") or "/"
    return f"{parsed.scheme}://{parsed.netloc.lower()}{path}"


async def capture_pages(
    session: BrowserSession,
    url: str,
    max_pages: int = 3,
    depth: int = 2,
    shot_path=None,  # noqa: ANN001
) -> dict:
    """Bounded same-origin crawl: root snapshot plus up to `max_pages - 1` pages."""
    root = await capture_snapshot(session, url, shot_path=shot_path)
    if max_pages <= 1 or depth <= 1:
        root["site_pages"] = []
        return root

    base = root.get("url") or url
    origin = urlparse(base).netloc
    seen = {_canonical(base)}
    pages: list[dict] = []
    queue: list[tuple[dict, int]] = [(root, 1)]

    def candidates(snapshot: dict) -> list[str]:
        found: list[str] = []
        for element in snapshot.get("elements", []):
            href = (element.get("href") or "").strip()
            if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
                continue
            absolute = urljoin(base, href)
            parsed = urlparse(absolute)
            if parsed.scheme not in ("http", "https") or parsed.netloc != origin:
                continue
            clean = parsed._replace(fragment="").geturl()
            key = _canonical(clean)
            lowered = key.lower()
            if key in seen or any(part in lowered for part in SKIP_LINK_PARTS):
                continue
            if lowered.endswith(SKIP_EXTENSIONS):
                continue
            seen.add(key)
            found.append(clean)
        return found

    while queue and len(pages) < max_pages - 1:
        snapshot, level = queue.pop(0)
        if level >= depth:
            continue
        for link in candidates(snapshot):
            if len(pages) >= max_pages - 1:
                break
            try:
                page_snap = await capture_snapshot(session, link)
            except Exception:  # noqa: BLE001 - one bad route must not fail the audit
                continue
            pages.append(
                {
                    "url": page_snap.get("url") or link,
                    "title": page_snap.get("title") or "",
                    "level": level + 1,
                    "elements": [
                        {k: e.get(k, "") for k in ("tag", "name", "label", "placeholder", "test_id", "href")}
                        for e in page_snap.get("elements", [])[:25]
                    ],
                    "console_errors": page_snap.get("console_errors", [])[:3],
                    "server_errors": page_snap.get("server_errors", [])[:3],
                    "page_errors": page_snap.get("page_errors", [])[:3],
                    "load_ms": page_snap.get("load_ms"),
                }
            )
            queue.append((page_snap, level + 1))

    root["site_pages"] = pages
    return root
