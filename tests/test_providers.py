"""Unit tests for the provider abstraction layer and MockProvider."""

import pytest

from kernel.providers import (
    MockProvider,
    ProviderRateLimitError,
    ProviderUnavailableError,
)
from kernel.types import KernelRequest, Message, Role


def _make_request(text: str = "Explain microservices briefly") -> KernelRequest:
    return KernelRequest(messages=[Message(role=Role.USER, content=text)])


async def test_mock_provider_generates_normalized_result() -> None:
    provider = MockProvider(name="mock-openai", latency_ms=1.0)
    req = _make_request("Hello kernel")

    result = await provider.generate(req, model="gpt-4o")

    assert provider.name == "mock-openai"
    assert result.provider == "mock-openai"
    assert result.model == "gpt-4o"
    assert "Hello kernel" in result.content
    assert result.usage.input_tokens > 0
    assert result.usage.output_tokens > 0
    assert result.usage.latency_ms == 1.0


async def test_mock_provider_simulates_custom_error() -> None:
    error = ProviderRateLimitError("mock-openai", "429 Too Many Requests")
    provider = MockProvider(name="mock-openai", latency_ms=0.0, fail_with=error)

    with pytest.raises(ProviderRateLimitError) as exc_info:
        await provider.generate(_make_request(), model="gpt-4o")

    assert exc_info.value.retryable is True
    assert "mock-openai" in str(exc_info.value)


async def test_mock_provider_unhealthy_raises_unavailable() -> None:
    provider = MockProvider(name="mock-gemini", latency_ms=0.0, healthy=False)

    assert await provider.health_check() is False
    with pytest.raises(ProviderUnavailableError):
        await provider.generate(_make_request(), model="gemini-2.5-pro")
