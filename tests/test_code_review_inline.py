"""Inline PR review comments + eval source tagging."""

from __future__ import annotations

import pytest

from zentriq import github_app
from zentriq.code_review import run_code_review
from zentriq.github_app import build_inline_review_comments, post_inline_review_comments

pytestmark = pytest.mark.api


def _finding(fid="abc123", severity="high", confidence=0.9, score=80.0, **kw):
    base = {
        "id": fid,
        "file": "auth/login.py",
        "line": 5,
        "category": "injection",
        "severity": severity,
        "confidence": confidence,
        "issue": "SQL injection via f-string",
        "fix": "Use a parameterized query",
        "score": score,
    }
    base.update(kw)
    return base


def test_builder_filters_threshold_severity_and_caps() -> None:
    findings = [
        _finding("critical1", severity="critical", confidence=0.95, score=95),
        _finding("high1", confidence=0.9),
        _finding("lowconf", confidence=0.5),
        _finding("medium1", severity="medium", confidence=0.99),
        _finding("high2", confidence=0.85, score=70),
        _finding("high3", confidence=0.85, score=60),
        _finding("high4", confidence=0.85, score=50),
        _finding("high5", confidence=0.85, score=40),
        _finding("high6", confidence=0.85, score=30),
    ]
    comments = build_inline_review_comments(findings)
    assert len(comments) == 5
    assert comments[0]["body"].find("zentriq-cr:critical1") > 0
    assert all(c["side"] == "RIGHT" and c["path"] == "auth/login.py" and c["line"] == 5 for c in comments)
    assert not any("lowconf" in c["body"] or "medium1" in c["body"] for c in comments)


class _Resp:
    def __init__(self, status: int = 200, payload=None) -> None:
        self.status_code = status
        self._payload = payload

    def json(self):
        return self._payload


class _FakeClient:
    posts: list[dict] = []
    existing: list[dict] = []

    def __init__(self, *args, **kwargs) -> None:
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc) -> bool:
        return False

    async def get(self, url, **kwargs):
        return _Resp(200, _FakeClient.existing)

    async def post(self, url, **kwargs):
        _FakeClient.posts.append(kwargs.get("json") or {})
        return _Resp(201, {"id": 1})


async def test_poster_skips_already_commented_findings(monkeypatch) -> None:
    _FakeClient.posts = []
    _FakeClient.existing = [{"body": "<!-- zentriq-cr:abc123 --> already posted"}]
    monkeypatch.setattr(github_app.httpx, "AsyncClient", _FakeClient)
    posted = await post_inline_review_comments(
        "o/r", 42, "sha1", [_finding("abc123"), _finding("def456")], token="tok"
    )
    assert posted == 1
    assert len(_FakeClient.posts) == 1
    sent = _FakeClient.posts[0]
    assert sent["event"] == "COMMENT" and sent["commit_id"] == "sha1"
    assert len(sent["comments"]) == 1 and "zentriq-cr:def456" in sent["comments"][0]["body"]


async def test_source_tagging_records_eval_replay() -> None:
    async def _fetch(repo: str, pr: int):
        return [
            {
                "filename": "a.py",
                "status": "added",
                "patch": "@@ -0,0 +1,1 @@\n+x = 1\n",
                "previous_filename": None,
            }
        ]

    report = await run_code_review(repo="o/r", pr_number=1, head_sha="s", fetcher=_fetch, source="eval_replay")
    assert report["meta"]["source"] == "eval_replay"
