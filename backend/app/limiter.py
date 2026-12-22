"""In-process rate limit for sign-in and institute setup.

One process only. Run a single API process, or put a shared limit in front,
before treating these numbers as a cluster-wide control.
"""

from __future__ import annotations

import time
from collections import deque
from threading import Lock


class SlidingLimiter:
    def __init__(self) -> None:
        self._events: dict[str, deque[float]] = {}
        self._lock = Lock()

    def allow(self, key: str, limit: int, window_seconds: int) -> bool:
        now = time.monotonic()
        with self._lock:
            bucket = self._events.setdefault(key, deque())
            while bucket and now - bucket[0] > window_seconds:
                bucket.popleft()
            if len(bucket) >= limit:
                return False
            bucket.append(now)
            if len(self._events) > 10000:
                self._events.clear()
                self._events[key] = deque([now])
            return True


limiter = SlidingLimiter()
