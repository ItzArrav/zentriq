"""Phase 1: diff parsing, chunking, caps, exclusions, deterministic rules."""

from __future__ import annotations

import json

import pytest

from zentriq.code_review import build_chunks, parse_patch, run_code_review
from zentriq.config import get_settings

pytestmark = pytest.mark.api


def _settings(**kw):
    base = get_settings()
    return base.model_copy(update=kw) if kw else base


def test_parse_patch_tracks_added_line_numbers_across_hunks() -> None:
    patch = (
        "@@ -1,3 +1,4 @@\n"
        " context one\n"
        "-removed line\n"
        "+added line\n"
        " context two\n"
        "@@ -10,2 +11,3 @@\n"
        "+another added\n"
        " tail context\n"
    )
    hunks = parse_patch(patch)
    assert len(hunks) == 2
    first = {ln.new_no: ln.text for ln in hunks[0] if ln.new_no is not None}
    assert first[2] == "added line"
    second = {ln.new_no: ln.text for ln in hunks[1] if ln.new_no is not None}
    assert second[11] == "another added"
    assert second[12] == "tail context"


def test_secret_file_finding_never_leaks_content() -> None:
    files = [
        {
            "filename": ".env",
            "status": "modified",
            "patch": "@@ -0,0 +1,1 @@\n+TOPSECRETVALUE=do-not-leak-me-123\n",
            "previous_filename": None,
        }
    ]
    chunks, findings, meta = build_chunks(files, repo="o/r", head_sha="abc", settings=_settings(), max_files=30)
    assert chunks == []
    assert len(findings) == 1
    assert findings[0].category == "secrets" and findings[0].severity == "high"
    assert "do-not-leak-me-123" not in json.dumps([f.model_dump(mode="json") for f in findings])
    assert meta["files_skipped"][0]["reason"] == "secret_file"


def test_hardcoded_secret_pattern_finding_and_redacted_chunk() -> None:
    files = [
        {
            "filename": "config/settings.py",
            "status": "added",
            "patch": '@@ -0,0 +1,2 @@\n+import os\n+API_KEY = "sk-live-abcdef1234567890"\n',
            "previous_filename": None,
        }
    ]
    chunks, findings, meta = build_chunks(files, repo="o/r", head_sha="abc", settings=_settings(), max_files=30)
    assert [f.category for f in findings] == ["secrets"]
    assert findings[0].line == 2
    assert "sk-live-abcdef1234567890" not in chunks[0].text
    assert meta["secrets_redacted"] >= 1


def test_exclusions_and_caps_are_reported_truthfully() -> None:
    files = [
        {"filename": "package-lock.json", "status": "modified", "patch": "@@ -0,0 +1,1 @@\n+x\n", "previous_filename": None},
        {"filename": "node_modules/lib/index.js", "status": "modified", "patch": "@@ -0,0 +1,1 @@\n+x\n", "previous_filename": None},
        {"filename": "src/big.py", "status": "modified", "patch": "@@ -0,0 +1,1 @@\n+" + "x" * 5000 + "\n", "previous_filename": None},
        {"filename": "src/small.py", "status": "modified", "patch": "@@ -0,0 +1,1 @@\n+y = 1\n", "previous_filename": None},
    ]
    settings = _settings(zentriq_code_review_max_patch_bytes=1000)
    chunks, findings, meta = build_chunks(files, repo="o/r", head_sha="abc", settings=settings, max_files=30)
    reasons = {s["file"]: s["reason"] for s in meta["files_skipped"]}
    assert reasons["package-lock.json"] == "lockfile_or_generated"
    assert reasons["node_modules/lib/index.js"] == "excluded_dir"
    assert meta["truncated"] is True
    assert "src/big.py" in meta["unreviewed_files"] or "src/small.py" in meta["unreviewed_files"]


def test_oversized_hunk_splits_without_losing_added_lines() -> None:
    lines = "\n".join(f"+value_{i} = {i}" for i in range(300))
    patch = f"@@ -0,0 +1,300 @@\n{lines}\n"
    files = [{"filename": "src/gen.py", "status": "modified", "patch": patch, "previous_filename": None}]
    chunks, findings, meta = build_chunks(
        files, repo="o/r", head_sha="abc",
        settings=_settings(zentriq_code_review_max_chunk_tokens=200),
        max_files=30,
    )
    assert len(chunks) > 1
    covered = set()
    for c in chunks:
        covered.update(c.added)
    assert covered == set(range(1, 301))


async def test_run_without_token_or_repo_skips_cleanly() -> None:
    no_repo = await run_code_review(repo="", pr_number=0)
    assert no_repo["status"] == "skipped" and no_repo["reason"] == "no_repo_or_pr"

    async def _no_token(repo: str, pr: int):
        return None

    skipped = await run_code_review(repo="o/r", pr_number=7, fetcher=_no_token)
    assert skipped["status"] == "skipped" and skipped["reason"] == "no_github_token"
    assert skipped["findings"] == []
