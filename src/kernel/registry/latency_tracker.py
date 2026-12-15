"""Exponential moving average (EMA) latency tracker for adaptive model routing."""

from __future__ import annotations


class LatencyTracker:
    """Tracks observed per-model response latency and computes adaptive speed scores."""

    def __init__(self, alpha: float = 0.3, reference_ms: float = 4000.0) -> None:
        self.alpha = alpha
        self.reference_ms = reference_ms
        self._ema_ms: dict[str, float] = {}

    def record(self, model_id: str, latency_ms: float) -> None:
        """Update the exponential moving average latency for a model."""
        if latency_ms <= 0:
            return
        prev = self._ema_ms.get(model_id)
        if prev is None:
            self._ema_ms[model_id] = round(latency_ms, 2)
        else:
            self._ema_ms[model_id] = round(
                (self.alpha * latency_ms) + ((1.0 - self.alpha) * prev),
                2,
            )

    def get_ema_ms(self, model_id: str) -> float | None:
        """Return current EMA latency in milliseconds, or None if never sampled."""
        return self._ema_ms.get(model_id)

    def effective_speed_score(self, model_id: str, static_speed: float) -> float:
        """Blend static catalog speed_score with observed live latency when available."""
        ema = self._ema_ms.get(model_id)
        if ema is None:
            return static_speed
        observed_speed = 1.0 / (1.0 + (ema / self.reference_ms))
        return round((0.6 * static_speed) + (0.4 * observed_speed), 4)
