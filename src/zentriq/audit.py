"""Structured per-run audit trail (actor, risk, blocked attempts, token usage)."""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .guardrails import redact_text
from .models import AuditLog, Run
from .schemas import TestPlan

log = logging.getLogger("zentriq.audit")

RISK_BASE = {"high": 80, "medium": 50, "low": 10}
# Resource-policy blocks (media) and DNS failures are not SSRF/security attempts.
SECURITY_BLOCK_REASONS = {
    "private_target",
    "private_host",
    "blocked_scheme",
    "missing_host",
    "url_credentials",
    "blocked_websocket",
    "guard_error",
    "websocket_guard_error",
}


def _risk_score(plan: TestPlan | None, blocked: int, injections: int) -> tuple[int, str]:
    risk = getattr(plan, "pr_risk", None) if plan is not None else None
    if risk is not None:
        level = str(getattr(risk, "level", "low") or "low")
        score = RISK_BASE.get(level, 10) + min(20, 4 * len(getattr(risk, "signals", []) or []))
        score += min(10, blocked)
        return min(100, score), level
    score = min(60, 10 * blocked + 10 * injections)
    return score, "low" if score < 20 else ("medium" if score < 50 else "high")


def build_run_audit(
    run: Run,
    plan: TestPlan | None,
    usage: dict[str, Any],
    *,
    security: dict[str, Any] | None = None,
) -> dict[str, Any]:
    security = security or {}
    config = run.config or {}
    blocked_stats = security.get("blocked_ssrf") or {}
    if not isinstance(blocked_stats, dict):
        blocked_stats = {"count": int(blocked_stats or 0), "by_reason": {}, "samples": []}
    all_by_reason = blocked_stats.get("by_reason") or {}
    security_by_reason = {
        reason: int(count)
        for reason, count in all_by_reason.items()
        if reason in SECURITY_BLOCK_REASONS
    }
    blocked_count = sum(security_by_reason.values())
    blocked_samples = [
        item for item in (blocked_stats.get("samples") or [])
        if isinstance(item, dict) and item.get("reason") in SECURITY_BLOCK_REASONS
    ]
    injection = int(security.get("injection_attempts") or 0)
    secrets = int(security.get("secrets_redacted") or 0)
    risk_score, risk_level = _risk_score(plan, blocked_count, injection)
    host = urlparse(run.url).hostname or ""
    actor = str(
        config.get("triggered_by")
        or config.get("actor")
        or config.get("source")
        or "api"
    )[:120]
    now = datetime.now(UTC).isoformat()
    counts = plan.counts() if plan is not None else {}
    selection = None
    if plan is not None and plan.test_selection is not None:
        sel = plan.test_selection
        selection = {
            "mode": sel.mode,
            "selected_count": sel.selected_count,
            "skipped_count": sel.skipped_count,
            "summary": sel.summary,
        }
    payload: dict[str, Any] = {
        "schema_version": 1,
        "event": "run.failed" if run.status == "FAILED" else "run.completed",
        "run_id": str(run.id),
        "workspace_id": str(run.workspace_id),
        "actor": actor,
        "target_url": redact_text(run.url or ""),
        "target_host": host,
        "product": run.product,
        "status": run.status,
        "gate": (run.stats or {}).get("gate"),
        "risk_score": risk_score,
        "risk_level": risk_level,
        "blocked_ssrf": blocked_count,
        "blocked_ssrf_by_reason": security_by_reason,
        "blocked_ssrf_samples": blocked_samples[:10],
        "blocked_requests_by_reason": all_by_reason,
        "injection_attempts": injection,
        "injection_samples": security.get("injection_samples") or [],
        "secrets_redacted": secrets,
        "token_usage": {
            "tokens_in": int(usage.get("tokens_in") or 0),
            "tokens_out": int(usage.get("tokens_out") or 0),
            "cost_usd": round(float(usage.get("cost_usd") or 0.0), 6),
            "model": usage.get("model"),
            "via": usage.get("via"),
        },
        "counts": counts,
        "test_selection": selection,
        "created_at": now,
    }
    return payload


async def record_run_audit(
    session: AsyncSession,
    run: Run,
    plan: TestPlan | None,
    usage: dict[str, Any],
    *,
    security: dict[str, Any] | None = None,
    artifact_dir: Path | None = None,
) -> dict[str, Any]:
    payload = build_run_audit(run, plan, usage, security=security)
    # Persist as artifact (best effort) for download / compliance export.
    if artifact_dir is not None:
        try:
            artifact_dir.mkdir(parents=True, exist_ok=True)
            (artifact_dir / "audit.json").write_text(
                json.dumps(payload, indent=2, ensure_ascii=False, default=str), encoding="utf-8"
            )
        except OSError as exc:
            log.warning("could not write audit artifact for %s: %s", run.id, exc)
    row = await session.scalar(select(AuditLog).where(AuditLog.run_id == run.id))
    if row is None:
        row = AuditLog(run_id=run.id, workspace_id=run.workspace_id)
        session.add(row)
    row.actor = payload["actor"]
    row.event = payload["event"]
    row.target_host = payload["target_host"][:255]
    row.product = payload["product"]
    row.status = payload["status"]
    row.risk_score = payload["risk_score"]
    row.risk_level = payload["risk_level"]
    row.blocked_ssrf = payload["blocked_ssrf"]
    row.injection_attempts = payload["injection_attempts"]
    row.secrets_redacted = payload["secrets_redacted"]
    row.tokens_in = payload["token_usage"]["tokens_in"]
    row.tokens_out = payload["token_usage"]["tokens_out"]
    row.cost_usd = payload["token_usage"]["cost_usd"]
    row.details = payload
    return payload
