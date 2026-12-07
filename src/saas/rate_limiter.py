"""In-memory sliding-window rate limiter per tenant."""

from __future__ import annotations

import time
from collections import deque


class SlidingWindowRateLimiter:
    def __init__(self, window_seconds: float = 60.0) -> None:
        """Initialize the rate limiter with a sliding window duration."""
        self.window_seconds = window_seconds
        self._requests: dict[str, deque[float]] = {}

    def check_and_record(self, tenant_id: str, limit: int) -> tuple[bool, int]:
        """Check if a request is allowed for the given tenant and record it."""
        now = time.monotonic()
        cutoff = now - self.window_seconds

        # Get or create the deque for the tenant
        timestamps = self._requests.setdefault(tenant_id, deque())

        # Remove expired timestamps from the left
        while timestamps and timestamps[0] <= cutoff:
            timestamps.popleft()

        if len(timestamps) >= limit:
            return False, 0  # Rate limit exceeded

        # Record the new request
        timestamps.append(now)
        return True, limit - len(timestamps)  # Allowed + remaining quota
