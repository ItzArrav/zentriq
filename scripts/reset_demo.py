"""Reset demo data: runs, events, RAG memory, usage counters and artifact files.

Workspaces and API keys are kept. Run with:

    uv run python scripts/reset_demo.py
"""

from __future__ import annotations

import asyncio
import shutil

from sqlalchemy import text

from zentriq.config import get_settings
from zentriq.db import get_session


async def reset() -> None:
    async with get_session() as session:
        await session.execute(text("TRUNCATE runs, run_cases, run_events, rag_memories CASCADE"))
        await session.execute(
            text(
                "UPDATE usage_periods SET audits_used = 0, tokens_in = 0, tokens_out = 0, cost_usd = 0"
            )
        )
        await session.commit()

    runs_dir = get_settings().runs_dir
    removed = 0
    for entry in runs_dir.iterdir():
        if entry.is_dir():
            shutil.rmtree(entry, ignore_errors=True)
            removed += 1
        elif entry.suffix == ".zip":
            entry.unlink(missing_ok=True)
            removed += 1

    print(f"Demo reset: database cleared, {removed} artifact entries removed from {runs_dir}")


if __name__ == "__main__":
    asyncio.run(reset())
