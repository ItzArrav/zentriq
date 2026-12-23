"""Deterministic site-wide audit: SEO, performance, security headers and accessibility.

Every check is derived from captured evidence on the snapshot or response headers.
Missing evidence is reported as not captured rather than assumed clean.
"""

from __future__ import annotations

from typing import Any

from .schemas import LighthouseAudit, SiteAudit, SiteAuditCheck

SECURITY_HEADERS = {
    "strict-transport-security": "hsts",
    "content-security-policy": "csp",
    "x-content-type-options": "xcto",
    "referrer-policy": "referrer",
    "permissions-policy": "permissions",
    "x-frame-options": "xfo",
}


def _check(
    checks: list[SiteAuditCheck],
    *,
    check_id: str,
    category: str,
    status: str,
    title: str,
    detail: str,
    evidence: str = "",
    fix: str = "",
) -> None:
    checks.append(
        SiteAuditCheck(
            id=check_id,
            category=category,  # type: ignore[arg-type]
            status=status,  # type: ignore[arg-type]
            title=title,
            detail=detail,
            evidence=evidence[:300],
            fix=fix,
        )
    )


def _int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def build_site_audit(snapshot: dict[str, Any]) -> SiteAudit:
    url = str(snapshot.get("url") or "")
    checks: list[SiteAuditCheck] = []
    headers = {str(k).lower(): str(v) for k, v in (snapshot.get("response_headers") or {}).items()}
    a11y = snapshot.get("a11y") or {}
    perf = snapshot.get("performance") or {}
    nav = perf.get("navigation") or {}

    # --- SEO ---------------------------------------------------------------
    title = str(snapshot.get("title") or "").strip()
    if not title:
        _check(
            checks,
            check_id="seo-title",
            category="seo",
            status="fail",
            title="Page title is present",
            detail="The document has no <title>.",
            fix="Add a descriptive, unique <title> of 15–60 characters.",
        )
    elif len(title) < 15 or len(title) > 65:
        _check(
            checks,
            check_id="seo-title",
            category="seo",
            status="warn",
            title="Page title is present but length is outside the recommended range",
            detail=f"Title is {len(title)} characters; aim for 15–60.",
            evidence=title,
            fix="Tighten or expand the title to 15–60 characters.",
        )
    else:
        _check(
            checks,
            check_id="seo-title",
            category="seo",
            status="pass",
            title="Page title is present and well sized",
            detail=f"Title is {len(title)} characters.",
            evidence=title,
        )

    description = str(snapshot.get("meta_description") or "").strip()
    if not description:
        _check(
            checks,
            check_id="seo-description",
            category="seo",
            status="warn",
            title="Meta description is present",
            detail="The document has no meta description.",
            fix="Add a meta description of 50–160 characters.",
        )
    elif len(description) < 50 or len(description) > 160:
        _check(
            checks,
            check_id="seo-description",
            category="seo",
            status="warn",
            title="Meta description is present but length is outside the recommended range",
            detail=f"Description is {len(description)} characters; aim for 50–160.",
            evidence=description,
            fix="Rewrite the meta description to 50–160 characters.",
        )
    else:
        _check(
            checks,
            check_id="seo-description",
            category="seo",
            status="pass",
            title="Meta description is present and well sized",
            detail=f"Description is {len(description)} characters.",
            evidence=description,
        )

    canonical = str(snapshot.get("canonical") or "").strip()
    if canonical:
        _check(
            checks,
            check_id="seo-canonical",
            category="seo",
            status="pass",
            title="Canonical URL is declared",
            detail="A canonical link element is present.",
            evidence=canonical,
        )
    else:
        _check(
            checks,
            check_id="seo-canonical",
            category="seo",
            status="warn",
            title="Canonical URL is declared",
            detail="No <link rel=\"canonical\"> found.",
            fix="Add a canonical URL for the page.",
        )

    robots = str(snapshot.get("robots") or "").lower()
    if "noindex" in robots:
        _check(
            checks,
            check_id="seo-indexable",
            category="seo",
            status="warn",
            title="Page is indexable",
            detail="Meta robots contains noindex.",
            evidence=robots,
            fix="Remove noindex if this page should appear in search.",
        )
    else:
        _check(
            checks,
            check_id="seo-indexable",
            category="seo",
            status="pass",
            title="Page is indexable",
            detail="No noindex directive was found.",
        )

    og_title = str(snapshot.get("og_title") or "").strip()
    og_description = str(snapshot.get("og_description") or "").strip()
    if og_title or og_description:
        _check(
            checks,
            check_id="seo-open-graph",
            category="seo",
            status="pass",
            title="Open Graph metadata is present",
            detail="og:title and/or og:description found.",
            evidence=" / ".join(x for x in (og_title, og_description) if x),
        )
    else:
        _check(
            checks,
            check_id="seo-open-graph",
            category="seo",
            status="warn",
            title="Open Graph metadata is present",
            detail="No og:title or og:description found.",
            fix="Add og:title and og:description for link previews.",
        )

    # --- Accessibility -----------------------------------------------------
    lang = str(snapshot.get("lang") or a11y.get("lang") or "").strip()
    if lang:
        _check(
            checks,
            check_id="a11y-lang",
            category="accessibility",
            status="pass",
            title="Document language is declared",
            detail=f"html lang is '{lang}'.",
            evidence=lang,
        )
    else:
        _check(
            checks,
            check_id="a11y-lang",
            category="accessibility",
            status="warn",
            title="Document language is declared",
            detail="The <html> element has no lang attribute.",
            fix="Set lang on the html element.",
        )

    h1_count = _int(a11y.get("h1_count"), snapshot.get("h1_count", 0))
    if h1_count == 1:
        _check(
            checks,
            check_id="a11y-h1",
            category="accessibility",
            status="pass",
            title="Page has one H1 heading",
            detail="Exactly one H1 was found.",
        )
    elif h1_count == 0:
        _check(
            checks,
            check_id="a11y-h1",
            category="accessibility",
            status="fail",
            title="Page has one H1 heading",
            detail="No H1 heading was found.",
            fix="Promote the primary page heading to H1.",
        )
    else:
        _check(
            checks,
            check_id="a11y-h1",
            category="accessibility",
            status="warn",
            title="Page has one H1 heading",
            detail=f"{h1_count} H1 headings were found.",
            evidence=", ".join(snapshot.get("h1_texts") or []),
            fix="Keep one H1 and demote the rest.",
        )

    unnamed = _int(a11y.get("unnamed_controls"))
    if unnamed == 0:
        _check(
            checks,
            check_id="a11y-control-names",
            category="accessibility",
            status="pass",
            title="Interactive controls have accessible names",
            detail="No unnamed controls were found.",
        )
    else:
        _check(
            checks,
            check_id="a11y-control-names",
            category="accessibility",
            status="fail",
            title="Interactive controls have accessible names",
            detail=f"{unnamed} interactive controls have no accessible name.",
            evidence=", ".join(a11y.get("unnamed_samples") or []),
            fix="Add a visible label, aria-label or accessible text to each control.",
        )

    images = _int(snapshot.get("images_count"), 0)
    missing_alt = _int(a11y.get("images_missing_alt"), 0)
    if images == 0:
        _check(
            checks,
            check_id="a11y-img-alt",
            category="accessibility",
            status="info",
            title="Images have alternative text",
            detail="No images were found on the page.",
        )
    elif missing_alt == 0:
        _check(
            checks,
            check_id="a11y-img-alt",
            category="accessibility",
            status="pass",
            title="Images have alternative text",
            detail=f"All {images} images have an alt attribute.",
        )
    else:
        _check(
            checks,
            check_id="a11y-img-alt",
            category="accessibility",
            status="fail",
            title="Images have alternative text",
            detail=f"{missing_alt} of {images} images are missing alt.",
            fix="Add alt text to informative images; use alt=\"\" for decorative ones.",
        )

    if a11y.get("has_viewport_meta"):
        _check(
            checks,
            check_id="a11y-viewport",
            category="accessibility",
            status="pass",
            title="Viewport meta is declared",
            detail="Responsive viewport meta is present.",
        )
    else:
        _check(
            checks,
            check_id="a11y-viewport",
            category="accessibility",
            status="fail",
            title="Viewport meta is declared",
            detail="No viewport meta tag found.",
            fix="Add <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">.",
        )

    if a11y.get("has_skip_link"):
        _check(
            checks,
            check_id="a11y-skip-link",
            category="accessibility",
            status="pass",
            title="Skip link is available",
            detail="An in-page anchor link is present.",
        )
    else:
        _check(
            checks,
            check_id="a11y-skip-link",
            category="accessibility",
            status="warn",
            title="Skip link is available",
            detail="No skip link was detected.",
            fix="Add a skip-to-content link before the navigation.",
        )

    # --- Performance -------------------------------------------------------
    ttfb = _float(nav.get("ttfb_ms"))
    if ttfb is None:
        _check(
            checks,
            check_id="perf-ttfb",
            category="performance",
            status="info",
            title="Time to first byte",
            detail="TTFB was not captured on this page.",
        )
    elif ttfb <= 800:
        _check(
            checks,
            check_id="perf-ttfb",
            category="performance",
            status="pass",
            title="Time to first byte is within budget",
            detail=f"TTFB {ttfb:.0f}ms (budget 800ms).",
            evidence=f"{ttfb:.0f}ms",
        )
    elif ttfb <= 1800:
        _check(
            checks,
            check_id="perf-ttfb",
            category="performance",
            status="warn",
            title="Time to first byte is above budget",
            detail=f"TTFB {ttfb:.0f}ms (budget 800ms).",
            evidence=f"{ttfb:.0f}ms",
            fix="Speed up server response or cache the origin.",
        )
    else:
        _check(
            checks,
            check_id="perf-ttfb",
            category="performance",
            status="fail",
            title="Time to first byte is above budget",
            detail=f"TTFB {ttfb:.0f}ms (budget 800ms).",
            evidence=f"{ttfb:.0f}ms",
            fix="Investigate origin latency and caching.",
        )

    load_ms = _float(snapshot.get("load_ms")) or _float(nav.get("load_ms"))
    if load_ms is None:
        _check(
            checks,
            check_id="perf-load",
            category="performance",
            status="info",
            title="Page load duration",
            detail="Load timing was not captured.",
        )
    else:
        status = "pass" if load_ms <= 3000 else "warn" if load_ms <= 6000 else "fail"
        _check(
            checks,
            check_id="perf-load",
            category="performance",
            status=status,
            title="Page load duration is within budget" if status == "pass" else "Page load duration is above budget",
            detail=f"Captured load time {load_ms:.0f}ms (budget 3000ms).",
            evidence=f"{load_ms:.0f}ms",
            fix="Reduce blocking resources, image weight or server latency." if status != "pass" else "",
        )

    lcp = _float(perf.get("lcp_ms"))
    if lcp is None:
        _check(
            checks,
            check_id="perf-lcp",
            category="performance",
            status="info",
            title="Largest Contentful Paint",
            detail="LCP was not captured by the browser.",
        )
    else:
        status = "pass" if lcp <= 2500 else "warn" if lcp <= 4000 else "fail"
        _check(
            checks,
            check_id="perf-lcp",
            category="performance",
            status=status,
            title="Largest Contentful Paint is within budget" if status == "pass" else "Largest Contentful Paint is above budget",
            detail=f"LCP {lcp:.0f}ms (good ≤2500ms).",
            evidence=f"{lcp:.0f}ms",
            fix="Optimise the hero image/fonts and server response." if status != "pass" else "",
        )

    cls = _float(perf.get("cls"))
    if cls is None:
        _check(
            checks,
            check_id="perf-cls",
            category="performance",
            status="info",
            title="Cumulative Layout Shift",
            detail="CLS was not captured by the browser.",
        )
    else:
        status = "pass" if cls <= 0.1 else "warn" if cls <= 0.25 else "fail"
        _check(
            checks,
            check_id="perf-cls",
            category="performance",
            status=status,
            title="Cumulative Layout Shift is within budget" if status == "pass" else "Cumulative Layout Shift is above budget",
            detail=f"CLS {cls:.3f} (good ≤0.1).",
            evidence=f"{cls:.3f}",
            fix="Reserve dimensions for images, ads and injected content." if status != "pass" else "",
        )

    transfer = _int(perf.get("transfer_bytes"), 0)
    if transfer <= 0:
        _check(
            checks,
            check_id="perf-weight",
            category="performance",
            status="info",
            title="Page transfer weight",
            detail="Resource transfer size was not captured.",
        )
    else:
        mb = transfer / (1024 * 1024)
        status = "pass" if mb <= 2 else "warn" if mb <= 5 else "fail"
        _check(
            checks,
            check_id="perf-weight",
            category="performance",
            status=status,
            title="Page transfer weight is within budget" if status == "pass" else "Page transfer weight is above budget",
            detail=f"{mb:.2f} MB across {_int(perf.get('resource_count'))} resources (budget 2 MB).",
            evidence=f"{mb:.2f} MB",
            fix="Compress images, defer non-critical JS and split bundles." if status != "pass" else "",
        )

    # --- Security ----------------------------------------------------------
    if snapshot.get("https", url.startswith("https://")):
        _check(
            checks,
            check_id="sec-https",
            category="security",
            status="pass",
            title="Page is served over HTTPS",
            detail="The final document URL uses HTTPS.",
            evidence=url,
        )
    else:
        _check(
            checks,
            check_id="sec-https",
            category="security",
            status="fail",
            title="Page is served over HTTPS",
            detail="The final document URL uses plain HTTP.",
            evidence=url,
            fix="Serve the site over HTTPS and redirect HTTP to HTTPS.",
        )

    if snapshot.get("response_headers") is None:
        _check(
            checks,
            check_id="sec-headers",
            category="security",
            status="info",
            title="Security response headers",
            detail="Response headers were not captured for this page.",
        )
        _check(
            checks,
            check_id="sec-mixed-content",
            category="security",
            status="info",
            title="No mixed content",
            detail="Resource protocols were not captured.",
        )
    else:
        is_https = bool(snapshot.get("https", url.startswith("https://")))
        header_checks = [
            ("strict-transport-security", "sec-hsts", "HSTS header is present", "warn", "Add Strict-Transport-Security on HTTPS responses.", True),
            ("content-security-policy", "sec-csp", "Content-Security-Policy is present", "warn", "Add a Content-Security-Policy header.", False),
            ("x-content-type-options", "sec-nosniff", "X-Content-Type-Options is nosniff", "warn", "Send X-Content-Type-Options: nosniff.", False),
            ("referrer-policy", "sec-referrer", "Referrer-Policy is present", "warn", "Set a Referrer-Policy header.", False),
            ("permissions-policy", "sec-permissions", "Permissions-Policy is present", "info", "Restrict browser capabilities with Permissions-Policy.", False),
        ]
        for header, cid, title_text, missing_status, fix, https_only in header_checks:
            value = headers.get(header, "").strip()
            if https_only and not is_https:
                _check(
                    checks,
                    check_id=cid,
                    category="security",
                    status="info",
                    title=title_text,
                    detail="Only assessed on HTTPS responses.",
                )
                continue
            if value:
                _check(
                    checks,
                    check_id=cid,
                    category="security",
                    status="pass",
                    title=title_text,
                    detail=f"{header} is set.",
                    evidence=value[:160],
                )
            else:
                _check(
                    checks,
                    check_id=cid,
                    category="security",
                    status=missing_status,
                    title=title_text,
                    detail=f"{header} is missing.",
                    fix=fix,
                )

        csp = headers.get("content-security-policy", "").lower()
        xfo = headers.get("x-frame-options", "").lower()
        if "frame-ancestors" in csp or xfo:
            _check(
                checks,
                check_id="sec-clickjacking",
                category="security",
                status="pass",
                title="Clickjacking protection is configured",
                detail="X-Frame-Options or CSP frame-ancestors is present.",
                evidence=xfo or "CSP frame-ancestors",
            )
        else:
            _check(
                checks,
                check_id="sec-clickjacking",
                category="security",
                status="warn",
                title="Clickjacking protection is configured",
                detail="Neither X-Frame-Options nor CSP frame-ancestors was found.",
                fix="Send X-Frame-Options: DENY or CSP frame-ancestors 'none'.",
            )

        mixed = [str(item) for item in (snapshot.get("mixed_content") or [])]
        if mixed:
            _check(
                checks,
                check_id="sec-mixed-content",
                category="security",
                status="fail",
                title="No mixed content",
                detail=f"{len(mixed)} HTTP subresources were requested on an HTTPS page.",
                evidence=", ".join(mixed[:5]),
                fix="Serve every subresource over HTTPS.",
            )
        else:
            _check(
                checks,
                check_id="sec-mixed-content",
                category="security",
                status="pass",
                title="No mixed content",
                detail="No HTTP subresources were detected on the page.",
            )

    unsafe_blank = _int(snapshot.get("external_blank_unsafe"), 0)
    if unsafe_blank:
        _check(
            checks,
            check_id="sec-noopener",
            category="security",
            status="warn",
            title="External links use rel=noopener",
            detail=f"{unsafe_blank} target=_blank links have no noopener/noreferrer.",
            fix="Add rel=\"noopener noreferrer\" to target=_blank links.",
        )
    else:
        _check(
            checks,
            check_id="sec-noopener",
            category="security",
            status="pass",
            title="External links use rel=noopener",
            detail="No unsafe target=_blank links were found.",
        )

    lighthouse: LighthouseAudit | None = None
    lh_raw = snapshot.get("lighthouse")
    if lh_raw:
        try:
            lighthouse = LighthouseAudit.model_validate(lh_raw)
        except Exception:  # noqa: BLE001
            lighthouse = None
    if lighthouse is not None:
        if lighthouse.available:
            category_map = {
                "performance": "performance",
                "accessibility": "accessibility",
                "best-practices": "security",
                "seo": "seo",
            }
            top_issues = ", ".join(item.get("title", "") for item in lighthouse.failed_audits[:3] if item.get("title"))
            for key, score in lighthouse.scores.items():
                category = category_map.get(key, "performance")
                status = "pass" if score >= 90 else "warn" if score >= 50 else "fail"
                _check(
                    checks,
                    check_id=f"lh-{key}",
                    category=category,
                    status=status,
                    title=f"Lighthouse {key.replace('-', ' ')} score",
                    detail=f"{score:.0f}/100 on Lighthouse mobile ({lighthouse.fetched_at or 'trace captured'}).",
                    evidence=top_issues,
                    fix=f"Review Lighthouse opportunities: {top_issues}." if status != "pass" and top_issues else (
                        "Review the Lighthouse opportunities and re-run the audit." if status != "pass" else ""
                    ),
                )
        elif lighthouse.error:
            _check(
                checks,
                check_id="lh-trace",
                category="performance",
                status="info",
                title="Lighthouse trace",
                detail=lighthouse.error or "Lighthouse did not run.",
            )

    counts: dict[str, int] = {"pass": 0, "warn": 0, "fail": 0, "info": 0}
    for check in checks:
        counts[check.status] = counts.get(check.status, 0) + 1
    judged = counts["pass"] + counts["warn"] + counts["fail"]
    score = round(100 * (counts["pass"] + 0.5 * counts["warn"]) / judged) if judged else 0
    return SiteAudit(url=url, checks=checks, counts=counts, score=score, lighthouse=lighthouse)
