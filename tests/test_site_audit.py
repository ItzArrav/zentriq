from __future__ import annotations

from zentriq.agents import fallback_plan
from zentriq.scaffolder import generate_markdown
from zentriq.site_audit import build_site_audit


def test_site_audit_scores_healthy_snapshot() -> None:
    snapshot = {
        "url": "https://example.test",
        "title": "Example QA audit workspace",
        "lang": "en",
        "meta_description": "A readable description that explains what this page offers to visitors in under one hundred and sixty characters.",
        "canonical": "https://example.test/",
        "og_title": "Example",
        "og_description": "Example description",
        "images_count": 2,
        "load_ms": 900,
        "https": True,
        "mixed_content": [],
        "external_blank_unsafe": 0,
        "a11y": {
            "interactive_count": 5,
            "unnamed_controls": 0,
            "h1_count": 1,
            "images_missing_alt": 0,
            "has_viewport_meta": True,
            "has_skip_link": True,
        },
        "response_headers": {
            "strict-transport-security": "max-age=31536000",
            "content-security-policy": "default-src 'self'; frame-ancestors 'none'",
            "x-content-type-options": "nosniff",
            "referrer-policy": "strict-origin-when-cross-origin",
            "permissions-policy": "camera=()",
        },
        "performance": {
            "lcp_ms": 1200,
            "cls": 0.02,
            "resource_count": 12,
            "transfer_bytes": 250_000,
            "navigation": {"ttfb_ms": 200, "load_ms": 900},
        },
    }

    audit = build_site_audit(snapshot)

    assert audit.score == 100
    assert audit.counts["fail"] == 0
    assert audit.counts["warn"] == 0
    assert {c.category for c in audit.checks} == {"seo", "performance", "security", "accessibility"}


def test_site_audit_reports_missing_evidence_and_failures() -> None:
    snapshot = {
        "url": "http://example.test",
        "title": "",
        "lang": "",
        "https": False,
        "a11y": {
            "interactive_count": 3,
            "unnamed_controls": 2,
            "h1_count": 0,
            "images_missing_alt": 1,
            "has_viewport_meta": False,
            "has_skip_link": False,
        },
        "images_count": 1,
        "mixed_content": ["http://cdn.example.test/app.js"],
    }

    audit = build_site_audit(snapshot)
    by_id = {check.id: check for check in audit.checks}

    assert audit.score < 100
    assert by_id["seo-title"].status == "fail"
    assert by_id["a11y-h1"].status == "fail"
    assert by_id["a11y-control-names"].status == "fail"
    assert by_id["a11y-img-alt"].status == "fail"
    assert by_id["a11y-viewport"].status == "fail"
    assert by_id["sec-https"].status == "fail"
    assert by_id["sec-headers"].status == "info"
    assert by_id["perf-ttfb"].status == "info"


def test_site_audit_marks_partial_headers_warn() -> None:
    snapshot = {
        "url": "https://example.test",
        "title": "Example QA audit workspace",
        "meta_description": "A readable description that explains what this page offers to visitors in under one hundred and sixty characters.",
        "canonical": "https://example.test/",
        "og_title": "Example",
        "og_description": "Example description",
        "a11y": {
            "unnamed_controls": 0,
            "h1_count": 1,
            "images_missing_alt": 0,
            "has_viewport_meta": True,
            "has_skip_link": True,
        },
        "response_headers": {"x-content-type-options": "nosniff"},
        "https": True,
    }

    audit = build_site_audit(snapshot)
    by_id = {check.id: check for check in audit.checks}

    assert by_id["sec-nosniff"].status == "pass"
    assert by_id["sec-csp"].status == "warn"
    assert by_id["sec-hsts"].status == "warn"


def test_site_audit_is_exported_to_markdown(snapshot) -> None:
    plan = fallback_plan(snapshot, role_or_state="guest")
    markdown = generate_markdown(plan, {"generated_at": "now", "via": "deterministic"})
    assert "## Site audit" in markdown
    assert "Score:" in markdown


def test_site_audit_merges_lighthouse_scores() -> None:
    snapshot = {
        "url": "https://example.test",
        "title": "Example QA audit workspace",
        "a11y": {"unnamed_controls": 0, "h1_count": 1, "images_missing_alt": 0, "has_viewport_meta": True},
        "https": True,
        "response_headers": None,
        "lighthouse": {
            "available": True,
            "filled_at": "now",
            "scores": {"performance": 42.0, "accessibility": 91.0, "best-practices": 88.0, "seo": 100.0},
            "metrics": {"lcp_ms": 4200.0},
            "failed_audits": [{"id": "largest-contentful-paint", "title": "LCP is high"}],
        },
    }

    audit = build_site_audit(snapshot)
    by_id = {c.id: c for c in audit.checks}

    assert audit.lighthouse is not None
    assert audit.lighthouse.available is True
    assert by_id["lh-performance"].status == "fail"
    assert by_id["lh-accessibility"].status == "pass"
    assert by_id["lh-best-practices"].status == "warn"
    assert by_id["lh-seo"].status == "pass"
