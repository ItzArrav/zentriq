from __future__ import annotations

import subprocess

from zentriq.config import get_settings
from zentriq.repo_fixer import _collect_files, _is_allowed_path, deterministic_patches, fix_repository
from zentriq.schemas import TestCase, TestPlan


def _plan(snapshot: dict) -> TestPlan:
    from zentriq.site_audit import build_site_audit

    audit = build_site_audit(snapshot)
    case = TestCase(
        id="TC-001",
        priority="P1",
        category="UI/Responsive",
        technique="Responsive / tap targets",
        role_or_state="guest",
        title="Mobile viewport has 44px tap targets",
        preconditions="",
        test_data="",
        steps=["Resize viewport"],
        action_type="mobile_check",
        locator_strategy="none",
        target_locator="",
        expected_result="Every interactive control is at least 44px",
        status="FAIL",
        actual_result="AssertionError: 1 tap target under 44px (Learn more)",
    )
    return TestPlan(
        product="web",
        target_url="https://example.test/",
        application_summary="Example page under audit.",
        site_audit=audit,
        test_cases=[case],
    )


def test_allowed_paths_reject_secrets_and_tests() -> None:
    assert _is_allowed_path("src/index.html")
    assert not _is_allowed_path("../secret.py")
    assert not _is_allowed_path("package-lock.json")
    assert not _is_allowed_path("tests/test_app.py")
    assert not _is_allowed_path("node_modules/pkg/index.js")


def test_deterministic_patches_fix_static_html_and_tap_targets(tmp_path) -> None:
    page = tmp_path / "index.html"
    page.write_text("<!doctype html><html><head><title>Example Domain</title></head><body><main>Hi</main></body></html>", encoding="utf-8")
    css = tmp_path / "styles.css"
    css.write_text("body { margin: 0; }\n", encoding="utf-8")
    files = _collect_files(tmp_path)
    snapshot = {
        "url": "https://example.test/",
        "title": "Example Domain",
        "https": True,
        "a11y": {
            "h1_count": 0,
            "unnamed_controls": 0,
            "images_missing_alt": 0,
            "has_viewport_meta": False,
            "has_skip_link": False,
        },
        "response_headers": None,
    }
    plan = _plan(snapshot)

    changes = deterministic_patches(plan, files)

    paths = {c.path for c in changes}
    assert "index.html" in paths
    assert "styles.css" in paths
    html_change = next(c for c in changes if c.path == "index.html")
    combined = "\n".join(c.after for c in changes if c.path == "index.html")
    assert 'meta name="viewport"' in combined
    assert 'rel="canonical"' in combined
    assert "<h1" in combined
    css_change = next(c for c in changes if c.path == "styles.css")
    assert "min-height: 44px" in css_change.after
    assert html_change.after != html_change.before


async def test_fix_repository_dry_run_uses_local_clone(tmp_path, monkeypatch) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "index.html").write_text(
        "<!doctype html><html><head><title>Example Domain</title></head><body><main>Hi</main></body></html>",
        encoding="utf-8",
    )
    (repo / "styles.css").write_text("body { margin: 0; }\n", encoding="utf-8")
    subprocess.run(["git", "init", "-b", "main"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True, capture_output=True)
    subprocess.run(
        ["git", "-c", "user.name=Test", "-c", "user.email=test@example.test", "commit", "-m", "init"],
        cwd=repo,
        check=True,
        capture_output=True,
    )
    settings = get_settings()
    monkeypatch.setattr(settings, "openrouter_api_key", "")
    monkeypatch.setattr(settings, "zentriq_data_dir", str(tmp_path / "data"))
    plan = _plan(
        {
            "url": "https://example.test/",
            "title": "Example Domain",
            "https": True,
            "a11y": {
                "h1_count": 0,
                "unnamed_controls": 0,
                "images_missing_alt": 0,
                "has_viewport_meta": False,
                "has_skip_link": False,
            },
            "response_headers": None,
        }
    )

    result = await fix_repository(
        plan,
        repo="owner/example",
        token="ghp_test_token",
        base_branch="main",
        run_id="12345678-0000-0000-0000-000000000000",
        dry_run=True,
        clone_url=repo.as_uri(),
    )

    assert result["status"] == "patched"
    assert result["source"] == "deterministic"
    assert "index.html" in result["files"]
    assert 'meta name="viewport"' in result["diff"]
    assert "ghp_test_token" not in result["diff"]


async def test_fix_repository_pushes_branch_to_local_remote(tmp_path, monkeypatch) -> None:
    origin = tmp_path / "origin.git"
    subprocess.run(["git", "init", "--bare", str(origin)], check=True, capture_output=True)
    seed = tmp_path / "seed"
    seed.mkdir()
    (seed / "index.html").write_text(
        "<!doctype html><html><head><title>Example Domain</title></head><body><main>Hi</main></body></html>",
        encoding="utf-8",
    )
    (seed / "styles.css").write_text("body { margin: 0; }\n", encoding="utf-8")
    subprocess.run(["git", "init", "-b", "main"], cwd=seed, check=True, capture_output=True)
    subprocess.run(["git", "add", "-A"], cwd=seed, check=True, capture_output=True)
    subprocess.run(
        ["git", "-c", "user.name=Test", "-c", "user.email=test@example.test", "commit", "-m", "init"],
        cwd=seed,
        check=True,
        capture_output=True,
    )
    subprocess.run(["git", "remote", "add", "origin", str(origin)], cwd=seed, check=True, capture_output=True)
    subprocess.run(["git", "push", "origin", "main"], cwd=seed, check=True, capture_output=True)

    settings = get_settings()
    monkeypatch.setattr(settings, "openrouter_api_key", "")
    monkeypatch.setattr(settings, "zentriq_data_dir", str(tmp_path / "data"))
    plan = _plan(
        {
            "url": "https://example.test/",
            "title": "Example Domain",
            "https": True,
            "a11y": {
                "h1_count": 0,
                "unnamed_controls": 0,
                "images_missing_alt": 0,
                "has_viewport_meta": False,
                "has_skip_link": False,
            },
            "response_headers": None,
        }
    )

    result = await fix_repository(
        plan,
        repo="owner/example",
        token="ghp_test_token",
        base_branch="main",
        run_id="abcdef12-0000-0000-0000-000000000000",
        dry_run=False,
        open_pr=False,
        clone_url=origin.as_uri(),
    )

    assert result["status"] == "branch_pushed"
    assert result["branch"].startswith("zentriq/fix-abcdef12")
    remote = subprocess.run(
        ["git", "ls-remote", "--heads", str(origin), result["branch"]],
        check=True,
        capture_output=True,
        text=True,
    )
    assert result["branch"] in remote.stdout
