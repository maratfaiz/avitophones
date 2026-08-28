from __future__ import annotations

import time
from collections import defaultdict, deque


class SlidingWindowLimiter:
    """In-process sliding-window rate limiter. A placeholder for a
    Redis-backed limiter or an Nginx `limit_req` zone in a real
    multi-worker/multi-replica deployment (state here is per-process and
    lost on restart) - documented in README - but enough to enforce a
    per-minute cap for a single-process dev/demo deployment.
    """

    def __init__(self, window_seconds: float = 60.0) -> None:
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str, limit: int, *, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        hits = self._hits[key]

        while hits and now - hits[0] > self.window_seconds:
            hits.popleft()

        if len(hits) >= limit:
            return False

        hits.append(now)
        return True
