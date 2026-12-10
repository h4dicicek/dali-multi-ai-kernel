"""Unit tests for real HTTP provider adapters using httpx.MockTransport (no network)."""

import json

import httpx
import pytest

from config import Settings
from kernel.factory import build_kernel_from_settings, build_providers_from_settings
from kernel.providers import (
    AnthropicProvider,
    GeminiProvider,
    MockProvider,
    OpenAICompatibleProvider,
    ProviderRateLimitError,
    ProviderTimeoutError,
    ProviderUnavailableError,
)
from kernel.types import KernelRequest, Message, Role


def _req() -> KernelRequest:
    return KernelRequest(
        messages=[
            Message(role=Role.SYSTEM, content="Be concise."),
            Message(role=Role.USER, content="What is FastAPI?"),
        ],
        temperature=0.4,
        max_tokens=128,
    )


async def test_openai_compatible_provider_success() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/chat/completions"
        assert request.headers["Authorization"] == "Bearer test-key"
        body = json.loads(request.content)
        assert body["model"] == "gpt-4o"
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": "FastAPI is a modern Python web framework."}}],
                "usage": {"prompt_tokens": 12, "completion_tokens": 9},
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        provider = OpenAICompatibleProvider(name="openai", api_key="test-key", client=client)
        result = await provider.generate(_req(), model="gpt-4o")

    assert result.provider == "openai"
    assert result.content == "FastAPI is a modern Python web framework."
    assert result.usage.input_tokens == 12
    assert result.usage.output_tokens == 9


async def test_anthropic_provider_success() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/messages"
        assert request.headers["x-api-key"] == "ant-key"
        body = json.loads(request.content)
        assert body["system"] == "Be concise."
        return httpx.Response(
            200,
            json={
                "content": [{"type": "text", "text": "FastAPI is async and fast."}],
                "usage": {"input_tokens": 15, "output_tokens": 7},
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        provider = AnthropicProvider(api_key="ant-key", client=client)
        result = await provider.generate(_req(), model="claude-3-5-sonnet-latest")

    assert result.provider == "anthropic"
    assert result.content == "FastAPI is async and fast."
    assert result.usage.total_tokens == 22


async def test_gemini_provider_success() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1beta/models/gemini-2.5-flash:generateContent"
        assert request.headers["x-goog-api-key"] == "gem-key"
        body = json.loads(request.content)
        assert body["systemInstruction"]["parts"][0]["text"] == "Be concise."
        assert body["contents"][0]["role"] == "user"
        assert body["generationConfig"]["maxOutputTokens"] == 128
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {"content": {"parts": [{"text": "FastAPI builds Python APIs quickly."}]}}
                ],
                "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 8},
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        provider = GeminiProvider(api_key="gem-key", client=client)
        result = await provider.generate(_req(), model="gemini-2.5-flash")

    assert provider.name == "gemini"
    assert result.provider == "gemini"
    assert result.content == "FastAPI builds Python APIs quickly."
    assert result.usage.input_tokens == 10
    assert result.usage.output_tokens == 8


async def test_gemini_provider_maps_http_errors_and_timeouts() -> None:
    def rate_limit_handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(429, text="Quota exceeded")

    async with httpx.AsyncClient(transport=httpx.MockTransport(rate_limit_handler)) as client:
        provider = GeminiProvider(api_key="gem-key", client=client)
        with pytest.raises(ProviderRateLimitError):
            await provider.generate(_req(), model="gemini-2.5-flash")

    def server_error_handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(503, text="Service unavailable")

    async with httpx.AsyncClient(transport=httpx.MockTransport(server_error_handler)) as client:
        provider = GeminiProvider(api_key="gem-key", client=client)
        with pytest.raises(ProviderUnavailableError):
            await provider.generate(_req(), model="gemini-2.5-flash")

    def timeout_handler(_: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out")

    async with httpx.AsyncClient(transport=httpx.MockTransport(timeout_handler)) as client:
        provider = GeminiProvider(api_key="gem-key", client=client)
        with pytest.raises(ProviderTimeoutError):
            await provider.generate(_req(), model="gemini-2.5-flash")


def test_factory_uses_mocks_when_no_keys_and_real_providers_when_configured() -> None:
    empty_settings = Settings(
        _env_file=None,  # type: ignore[call-arg]
        openai_api_key="",
        anthropic_api_key="",
        gemini_api_key="",
        deepseek_api_key="",
        groq_api_key="",
        openrouter_api_key="",
        ollama_base_url="",
    )
    mock_providers = build_providers_from_settings(empty_settings)
    assert all(isinstance(p, MockProvider) for p in mock_providers.values())

    configured_settings = Settings(
        _env_file=None,  # type: ignore[call-arg]
        openai_api_key="sk-test",
        gemini_api_key="gm-test",
        ollama_base_url="http://localhost:11434/v1",
    )
    kernel = build_kernel_from_settings(configured_settings)
    assert isinstance(kernel.providers["openai"], OpenAICompatibleProvider)
    assert isinstance(kernel.providers["gemini"], GeminiProvider)
    assert isinstance(kernel.providers["ollama"], OpenAICompatibleProvider)
    assert "anthropic" not in kernel.providers
