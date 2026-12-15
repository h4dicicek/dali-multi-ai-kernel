"""In-memory sliding-window rate limiter per tenant with bounded key cleanup."""

from __future__ import annotations

import time
from collections import deque


class SlidingWindowRateLimiter:
    def __init__(self, window_seconds: float = 60.0, max_tracked_keys: int = 4096) -> None:
        """Initialize the rate limiter with a sliding window and bounded key map."""
        self.window_seconds = window_seconds
        self.max_tracked_keys = max_tracked_keys
        self._requests: dict[str, deque[float]] = {}

    def _prune_expired_keys(self, cutoff: float) -> None:
        """Evict all keys whose sliding windows have completely expired."""
        empty_keys: list[str] = []
        for key, dq in self._requests.items():
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if not dq:
                empty_keys.append(key)
        for key in empty_keys:
            self._requests.pop(key, None)

    def check_and_record(self, tenant_id: str, limit: int) -> tuple[bool, int]:
        """Check if a request is allowed for the given tenant and record it."""
        now = time.monotonic()
        cutoff = now - self.window_seconds

        if tenant_id not in self._requests and len(self._requests) >= self.max_tracked_keys:
            self._prune_expired_keys(cutoff)
            if len(self._requests) >= self.max_tracked_keys:
                oldest_key = next(iter(self._requests))
                self._requests.pop(oldest_key, None)

        timestamps = self._requests.get(tenant_id)
        if timestamps is None:
            timestamps = deque()
            self._requests[tenant_id] = timestamps
        else:
            while timestamps and timestamps[0] <= cutoff:
                timestamps.popleft()

        if len(timestamps) >= limit:
            return False, 0

        timestamps.append(now)
        return True, limit - len(timestamps)
