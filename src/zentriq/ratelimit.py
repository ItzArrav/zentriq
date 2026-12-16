"""Sliding-window rate limiting for API, run creation and /mcp endpoints.

The store is intentionally in-process (single uvicorn worker deployment). Keys
store only a hash of API tokens, never the raw credential.
"""

from __future__ import annotations

import asyncio
import hashlib
import math
import time
from collections import defaultdict, deque
from dataclasses import dataclass


@dataclass
class RateDecision:
    allowed: bool
    limit: int
    remaining: int
    reset_after: int
    retry_after: int = 0


class SlidingWindowLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = asyncio.Lock()

    async def check(
        self,
        key: str,
        *,
        limit: int,
        window_sec: float = 60.0,
        now: float | None = None,
        consume: bool = True,
    ) -> RateDecision:
        limit = max(1, int(limit))
        window = max(1.0, float(window_sec))
        current = time.monotonic() if now is None else now
        async with self._lock:
            bucket = self._hits[key]
            cutoff = current - window
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            # Opportunistically drop idle keys so abusive unique IP/token values
            # cannot grow the dictionary without bound.
            if len(self._hits) > 5000:
                for stale_key in list(self._hits)[:1000]:
                    if stale_key != key and not self._hits[stale_key]:
                        self._hits.pop(stale_key, None)
            remaining = max(0, limit - len(bucket))
            if len(bucket) >= limit:
                retry = max(1, int(math.ceil(window - (current - bucket[0]))))
                return RateDecision(False, limit, 0, retry, retry)
            if consume:
                bucket.append(current)
                remaining = max(0, limit - len(bucket))
            reset_after = int(math.ceil(window - (current - bucket[0]))) if bucket else int(math.ceil(window))
            return RateDecision(True, limit, remaining, max(1, reset_after))

    async def reset(self, prefix: str | None = None) -> None:
        async with self._lock:
            if prefix is None:
                self._hits.clear()
                return
            for key in list(self._hits):
                if key.startswith(prefix):
                    self._hits.pop(key, None)


rate_limiter = SlidingWindowLimiter()


def token_fingerprint(raw: str) -> str:
    return hashlib.sha256(raw.strip().encode("utf-8")).hexdigest()[:24]
