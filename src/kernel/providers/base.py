"""Abstract contract and exception hierarchy for all AI providers.

Every provider adapter (OpenAI, Anthropic, Gemini, OpenAI-compatible, Mock)
must implement `BaseProvider` so the router and orchestrator remain 100%
provider-agnostic (see ADR-001).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator

from pydantic import BaseModel, Field

from kernel.types import KernelRequest, UsageMetrics


class ProviderError(Exception):
    """Base exception raised by any AI provider."""

    def __init__(self, provider: str, message: str, *, retryable: bool = True) -> None:
        self.provider = provider
        self.retryable = retryable
        super().__init__(f"[{provider}] {message}")


class ProviderRateLimitError(ProviderError):
    """Raised when a provider responds with HTTP 429 / quota limit."""

    def __init__(self, provider: str, message: str = "Rate limit exceeded") -> None:
        super().__init__(provider, message, retryable=True)


class ProviderTimeoutError(ProviderError):
    """Raised when a provider call exceeds its timeout budget."""

    def __init__(self, provider: str, message: str = "Request timed out") -> None:
        super().__init__(provider, message, retryable=True)


class ProviderUnavailableError(ProviderError):
    """Raised when a provider is down or returns 5xx errors."""

    def __init__(self, provider: str, message: str = "Provider unavailable") -> None:
        super().__init__(provider, message, retryable=True)


class ProviderResult(BaseModel):
    """Normalized output returned by a single provider call."""

    provider: str
    model: str
    content: str
    usage: UsageMetrics = Field(default_factory=UsageMetrics)


class BaseProvider(ABC):
    """Unified async interface that every AI provider must implement."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique provider identifier (e.g., 'openai', 'anthropic', 'gemini', 'mock')."""

    @abstractmethod
    async def generate(self, request: KernelRequest, model: str) -> ProviderResult:
        """Generate a completion for the given request and model."""

    async def generate_stream(
        self,
        request: KernelRequest,
        model: str,
    ) -> AsyncIterator[str | ProviderResult]:
        """Yield incremental text deltas followed by the final ProviderResult."""
        result = await self.generate(request, model)
        if result.content:
            yield result.content
        yield result

    async def health_check(self) -> bool:
        """Return True if the provider is reachable and healthy."""
        return True
