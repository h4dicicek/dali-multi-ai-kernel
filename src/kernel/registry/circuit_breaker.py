"""Per-provider Circuit Breaker to isolate failing providers automatically."""

from __future__ import annotations

import time
from enum import StrEnum


class CircuitState(StrEnum):
    """Possible states of a provider's circuit breaker."""

    CLOSED = "closed"  # Healthy: requests flow normally
    OPEN = "open"  # Tripped: requests are blocked until cooldown expires
    HALF_OPEN = "half_open"  # Cooldown expired: allow a probe request to test recovery


class CircuitBreaker:
    def __init__(
        self,
        failure_threshold: int = 2,
        recovery_timeout_seconds: float = 30.0,
    ) -> None:
        self.failure_threshold = failure_threshold
        self.recovery_timeout_seconds = recovery_timeout_seconds
        self._failures: dict[str, int] = {}
        self.opened_at: dict[str, float] = {}

    def state(self, provider: str) -> CircuitState:
        if provider not in self.opened_at:
            return CircuitState.CLOSED
        elapsed = time.monotonic() - self.opened_at[provider]
        if elapsed >= self.recovery_timeout_seconds:
            return CircuitState.HALF_OPEN
        return CircuitState.OPEN

    def is_available(self, provider: str) -> bool:
        return self.state(provider) != CircuitState.OPEN

    def record_failure(self, provider: str) -> None:
        self._failures[provider] = self._failures.get(provider, 0) + 1
        if self._failures[provider] >= self.failure_threshold:
            self.opened_at[provider] = time.monotonic()

    def record_success(self, provider: str) -> None:
        self._failures[provider] = 0
        self.opened_at.pop(provider, None)
