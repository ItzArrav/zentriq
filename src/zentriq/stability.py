"""Multi-run case stability: last-5-run pass rate, flakiness score and p95 duration."""

from __future__ import annotations

import hashlib
import math
import re
import uuid
from typing import Any
from urllib.parse import urlparse

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .db import get_session
from .guardrails import redact_text
from .models import CaseRunHistory
from .schemas import CaseStability, TestCase, TestPlan

MAX_HISTORY_RUNS = 5


def _norm_route(value: str) -> str:
    raw = (value or "").strip()
    if not raw:
        return "/"
    path = urlparse(raw).path if raw.startswith(("http://", "https://")) else raw.split("?", 1)[0]
    if not path.startswith("/"):
        path = "/" + path
    return (path.rstrip("/") or "/").lower()


def _norm_text(value: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", (value or "").lower()))


def stability_key(case: TestCase) -> str:
    """Stable identity across runs: route + action type + normalized title."""
    route = _norm_route(case.route or (case.target_locator if case.locator_strategy == "url" else "/"))
    raw = "|".join([route, case.action_type, _norm_text(case.title)[:160]])
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:40]


def summarize_stability(case: TestCase, prior: list[dict[str, Any]]) -> CaseStability:
    """Combine prior runs (oldest -> newest passed here) with the current case."""
    prior = prior[-(MAX_HISTORY_RUNS - 1):]
    statuses = [str(row.get("status") or "NOT_RUN") for row in prior]
    durations = [int(row.get("duration_ms") or 0) for row in prior if int(row.get("duration_ms") or 0) > 0]
    current_status = case.status if case.status != "NOT_RUN" else "NOT_RUN"
    if case.status in ("PASS", "FAIL", "BLOCKED") or prior:
        statuses.append(current_status)
    if case.elapsed_ms > 0:
        durations.append(int(case.elapsed_ms))
    runs = len(statuses)
    pass_count = sum(1 for status in statuses if status == "PASS")
    pass_rate = round(pass_count / runs, 3) if runs else 0.0
    flakiness = round(4 * pass_rate * (1 - pass_rate), 2) if runs >= 2 else 0.0
    if durations:
        ordered = sorted(durations)
        idx = max(0, min(len(ordered) - 1, math.ceil(0.95 * len(ordered)) - 1))
        p95 = int(ordered[idx])
    else:
        p95 = 0
    return CaseStability(
        case_id=case.id,
        case_key=stability_key(case),
        runs=runs,
        pass_rate=pass_rate,
        flakiness_score=flakiness,
        p95_duration_ms=p95,
        statuses=statuses[-MAX_HISTORY_RUNS:],
        prior_pass_count=sum(1 for row in prior if row.get("status") == "PASS"),
        prior_runs=len(prior),
        enough_history=runs >= 3,
    )


async def load_plan_stability(
    workspace_id: str | uuid.UUID,
    plan: TestPlan,
    *,
    session: AsyncSession | None = None,
) -> list[CaseStability]:
    """Query last 4 prior runs per stable case key, then combine with current results."""
    keys = [stability_key(case) for case in plan.test_cases]
    if not keys:
        return []
    by_key: dict[str, list[dict[str, Any]]] = {}
    try:
        workspace_uuid = uuid.UUID(str(workspace_id))
        query = (
            select(CaseRunHistory)
            .where(
                CaseRunHistory.workspace_id == workspace_uuid,
                CaseRunHistory.case_key.in_(list(dict.fromkeys(keys))),
            )
            .order_by(CaseRunHistory.created_at.desc(), CaseRunHistory.id.desc())
            .limit(2000)
        )
        if session is not None:
            rows = (await session.scalars(query)).all()
        else:
            async with get_session() as own_session:
                rows = (await own_session.scalars(query)).all()
        for row in rows:
            bucket = by_key.setdefault(row.case_key, [])
            if len(bucket) < MAX_HISTORY_RUNS - 1:
                bucket.append(
                    {
                        "status": row.status,
                        "duration_ms": row.duration_ms,
                        "created_at": row.created_at,
                    }
                )
        for bucket in by_key.values():
            bucket.reverse()
    except Exception:  # noqa: BLE001 - stability is additive evidence; keep current-run only on failure
        by_key = {}
    return [summarize_stability(case, by_key.get(stability_key(case), [])) for case in plan.test_cases]


async def record_plan_history(
    session: AsyncSession,
    *,
    run_id: uuid.UUID,
    workspace_id: uuid.UUID,
    plan: TestPlan,
) -> int:
    """Persist one history row per executed case (idempotent per run)."""
    existing = (
        await session.scalars(select(CaseRunHistory.id).where(CaseRunHistory.run_id == run_id).limit(1))
    ).first()
    if existing is not None:
        return 0
    written = 0
    for case in plan.test_cases:
        if case.status not in ("PASS", "FAIL", "BLOCKED"):
            continue
        session.add(
            CaseRunHistory(
                workspace_id=workspace_id,
                run_id=run_id,
                case_id=case.id,
                case_key=stability_key(case),
                title=redact_text(case.title)[:1000],
                route=redact_text(case.route or "")[:1024],
                status=case.status,
                duration_ms=max(0, int(case.elapsed_ms or 0)),
                retries=max(0, int(case.retries or 0)),
                healed=bool(case.healed),
            )
        )
        written += 1
    return written
