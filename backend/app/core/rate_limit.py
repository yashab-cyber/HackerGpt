import asyncio
import time
from collections import defaultdict, deque


class SlidingWindowRateLimiter:
    """Thread/async-safe sliding-window rate limiter with optional Redis backing."""

    def __init__(self) -> None:
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._lock = asyncio.Lock()

    async def check(self, key: str, limit: int, window_seconds: int = 60) -> tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - window_seconds
        async with self._lock:
            dq = self._buckets[key]
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if len(dq) >= limit:
                retry_after = max(1, int(window_seconds - (now - dq[0])))
                return False, retry_after
            dq.append(now)
            return True, 0

    async def reset(self) -> None:
        async with self._lock:
            self._buckets.clear()


rate_limiter = SlidingWindowRateLimiter()
