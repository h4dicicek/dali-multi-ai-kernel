"""Deterministic mock provider for local development, testing, and failure simulation."""

from __future__ import annotations

import asyncio

from kernel.providers.base import (
    BaseProvider,
    ProviderError,
    ProviderResult,
    ProviderUnavailableError,
)
from kernel.types import KernelRequest, UsageMetrics

# =============================================================================
# YOUR TURN (Pair Programming — Phase 3.1)
# Implement `MockProvider` by inheriting from `BaseProvider`.
# When done, run `pytest` and `ruff check .` to verify!
# =============================================================================


class MockProvider(BaseProvider):
    def __init__(
        self,
        name: str = "mock",
        latency_ms: float = 5.0,
        fail_with: ProviderError | None = None,
        healthy: bool = True,
    ) -> None:

        self._name = name
        self.latency_ms = latency_ms
        self.fail_with = fail_with
        self.healthy = healthy

    @property
    def name(self) -> str:
        return self._name

    async def generate(self, request: KernelRequest, model: str) -> ProviderResult:
        if self.latency_ms > 0:
            await asyncio.sleep(self.latency_ms / 1000.0)
        if self.fail_with is not None:
            raise self.fail_with
        if not self.healthy:
            raise ProviderUnavailableError(self.name)
        prompt = request.last_user_message
        content = f"[{self.name}/{model} Response to {prompt}]"
        input_tokens = max(1, len(prompt.split()) * 2)
        output_tokens = max(1, len(content.split()) * 2)
        return ProviderResult(
            provider=self.name,
            model=model,
            content=content,
            usage=UsageMetrics(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                estimated_cost_usd=0.0001,
                latency_ms=self.latency_ms,
            ),
        )

    async def health_check(self) -> bool:
        return self.healthy
