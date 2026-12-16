"""Vector-based defect memory (pgvector) with lexical re-ranking.

Embeddings are deterministic hashed bag-of-words vectors so the whole RAG path
works offline and at zero cost. Swap `embed_text` for a real embedding endpoint
without touching the retrieval/store code.
"""

from __future__ import annotations

import hashlib
import math
import re
import uuid
from urllib.parse import urlparse

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .config import get_settings
from .guardrails import redact_text
from .models import RagMemory
from .schemas import TestPlan

_TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9_+.-]{1,}")


def embed_text(text: str) -> list[float]:
    dim = get_settings().zentriq_embedding_dim
    vector = [0.0] * dim
    tokens = _TOKEN_RE.findall((text or "").lower())
    for token in tokens:
        digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
        index = int.from_bytes(digest[:4], "big") % dim
        sign = 1.0 if digest[4] & 1 else -1.0
        vector[index] += sign * (1.0 + math.log(1 + len(token)))
    norm = math.sqrt(sum(v * v for v in vector))
    if norm <= 0:
        return vector
    return [v / norm for v in vector]


def _lexical(query: str, text: str) -> float:
    q = set(_TOKEN_RE.findall((query or "").lower()))
    t = set(_TOKEN_RE.findall((text or "").lower()))
    if not q or not t:
        return 0.0
    return len(q & t) / len(q)


async def retrieve_memories(
    session: AsyncSession,
    workspace_id: uuid.UUID,
    query: str,
    *,
    domain: str | None = None,
    top_k: int = 6,
) -> list[str]:
    qvec = embed_text(query)
    distance = RagMemory.embedding.cosine_distance(qvec).label("distance")
    stmt = select(RagMemory, distance).where(RagMemory.workspace_id == workspace_id)
    if domain:
        stmt = stmt.where(RagMemory.domain == domain)
    stmt = stmt.order_by(distance).limit(max(top_k * 4, 20))
    rows = (await session.execute(stmt)).all()
    if not rows:
        return []

    scored: list[tuple[float, RagMemory]] = []
    for memory, dist in rows:
        similarity = 1.0 - float(dist or 1.0)
        score = 0.75 * similarity + 0.25 * _lexical(query, f"{memory.title} {memory.content}")
        scored.append((score, memory))
    scored.sort(key=lambda x: x[0], reverse=True)

    out: list[str] = []
    for score, memory in scored[:top_k]:
        out.append(
            redact_text(
                f"[{memory.kind}] {memory.title} — {memory.content} "
                f"(similarity {score:.2f}, {memory.domain})"
            )
        )
    return out


async def remember_plan(
    session: AsyncSession,
    workspace_id: uuid.UUID,
    plan: TestPlan,
    *,
    max_items: int = 30,
) -> int:
    """Persist failures, self-healed locators and testability findings."""
    domain = urlparse(plan.target_url).hostname or ""
    items: list[tuple[str, str, str, dict]] = []

    for tc in plan.test_cases:
        if tc.status == "FAIL":
            items.append(
                (
                    "failure",
                    f"{tc.priority} {tc.category}: {tc.title}",
                    f"locator={tc.locator_strategy}:{tc.target_locator or '-'} | "
                    f"expected={tc.expected_result} | actual={tc.actual_result}",
                    {"case_id": tc.id, "priority": tc.priority, "category": tc.category},
                )
            )
        elif tc.healed:
            items.append(
                (
                    "heal",
                    f"Healed locator for {tc.title}",
                    f"new_locator={tc.locator_strategy}:{tc.target_locator} | note={tc.heal_note}",
                    {"case_id": tc.id},
                )
            )

    for finding in plan.testability_findings:
        items.append(
            (
                "testability",
                f"{finding.area}: {finding.issue}",
                finding.fix_recommendation,
                {"impact": finding.impact},
            )
        )

    for kind, title, content, meta in items[:max_items]:
        safe_title = redact_text(title)[:500]
        safe_content = redact_text(content)[:4000]
        session.add(
            RagMemory(
                workspace_id=workspace_id,
                domain=domain,
                kind=kind,
                title=safe_title,
                content=safe_content,
                meta=meta,
                embedding=embed_text(f"{safe_title} {safe_content} {domain}"),
            )
        )
    await session.flush()
    return min(len(items), max_items)
