"""Per-run event bus: powers the live SSE console and persists run history."""

from __future__ import annotations

import asyncio
import time
import uuid
from collections import defaultdict

from sqlalchemy import select

from .db import get_session
from .guardrails import redact_obj, redact_text
from .models import RunEvent


class EventBus:
    def __init__(self) -> None:
        self._subs: dict[str, set[asyncio.Queue]] = defaultdict(set)
        self._seq: dict[str, int] = defaultdict(int)
        self._lock = asyncio.Lock()

    def subscribe(self, run_id: str) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=500)
        self._subs[run_id].add(q)
        return q

    def unsubscribe(self, run_id: str, q: asyncio.Queue) -> None:
        self._subs[run_id].discard(q)
        if not self._subs[run_id]:
            self._subs.pop(run_id, None)

    async def emit(
        self,
        run_id: str | uuid.UUID,
        event_type: str,
        *,
        phase: str = "",
        message: str = "",
        payload: dict | None = None,
        persist: bool = True,
    ) -> dict:
        rid = str(run_id)
        async with self._lock:
            self._seq[rid] += 1
            seq = self._seq[rid]

        safe_message = redact_text(str(message or ""))[:4000]
        safe_payload = redact_obj(payload or {})
        event = {
            "seq": seq,
            "type": event_type,
            "phase": phase,
            "message": safe_message,
            "payload": safe_payload,
            "ts": time.time(),
        }

        if persist:
            try:
                async with get_session() as session:
                    session.add(
                        RunEvent(
                            run_id=uuid.UUID(rid),
                            seq=seq,
                            type=event_type,
                            phase=phase,
                            message=safe_message,
                            payload=safe_payload,
                        )
                    )
                    await session.commit()
            except Exception:  # never let telemetry break a run
                pass

        for q in list(self._subs.get(rid, ())):
            try:
                q.put_nowait(event)
            except asyncio.QueueFull:
                pass
        return event

    async def replay(self, run_id: str, after_seq: int = 0) -> list[dict]:
        async with get_session() as session:
            rows = (
                await session.scalars(
                    select(RunEvent)
                    .where(RunEvent.run_id == uuid.UUID(run_id), RunEvent.seq > after_seq)
                    .order_by(RunEvent.seq)
                )
            ).all()
        return [
            {
                "seq": r.seq,
                "type": r.type,
                "phase": r.phase,
                "message": r.message,
                "payload": r.payload or {},
                "ts": r.created_at.timestamp() if r.created_at else 0,
            }
            for r in rows
        ]


bus = EventBus()
