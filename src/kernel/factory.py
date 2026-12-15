"""Factory helpers to assemble a configured AIKernel from runtime settings."""

from __future__ import annotations

from pathlib import Path

import httpx

from config import Settings
from kernel.cache import TTLResponseCache
from kernel.orchestrator import AIKernel
from kernel.providers import (
    AnthropicProvider,
    BaseProvider,
    GeminiProvider,
    MockProvider,
    OpenAICompatibleProvider,
)
from kernel.registry import create_default_registry


def build_providers_from_settings(
    settings: Settings,
    *,
    http_client: httpx.AsyncClient | None = None,
) -> dict[str, BaseProvider]:
    """Instantiate all providers that have credentials/endpoints configured."""
    providers: dict[str, BaseProvider] = {}
    timeout = settings.request_timeout_seconds

    if settings.openai_api_key:
        providers["openai"] = OpenAICompatibleProvider(
            name="openai",
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
            timeout_seconds=timeout,
            client=http_client,
        )

    if settings.anthropic_api_key:
        providers["anthropic"] = AnthropicProvider(
            api_key=settings.anthropic_api_key,
            base_url=settings.anthropic_base_url,
            timeout_seconds=timeout,
            client=http_client,
        )

    if settings.gemini_api_key:
        providers["gemini"] = GeminiProvider(
            api_key=settings.gemini_api_key,
            base_url=settings.gemini_base_url,
            timeout_seconds=timeout,
            client=http_client,
        )

    if settings.deepseek_api_key:
        providers["deepseek"] = OpenAICompatibleProvider(
            name="deepseek",
            api_key=settings.deepseek_api_key,
            base_url=settings.deepseek_base_url,
            timeout_seconds=timeout,
            client=http_client,
        )

    if settings.groq_api_key:
        providers["groq"] = OpenAICompatibleProvider(
            name="groq",
            api_key=settings.groq_api_key,
            base_url=settings.groq_base_url,
            timeout_seconds=timeout,
            client=http_client,
        )

    if settings.openrouter_api_key:
        providers["openrouter"] = OpenAICompatibleProvider(
            name="openrouter",
            api_key=settings.openrouter_api_key,
            base_url=settings.openrouter_base_url,
            timeout_seconds=timeout,
            client=http_client,
        )

    if settings.ollama_base_url:
        providers["ollama"] = OpenAICompatibleProvider(
            name="ollama",
            api_key="",
            base_url=settings.ollama_base_url,
            timeout_seconds=settings.ollama_timeout_seconds,
            client=http_client,
        )

    if not providers and settings.use_mock_when_unconfigured:
        for name in ("openai", "anthropic", "gemini", "deepseek"):
            providers[name] = MockProvider(name=name, latency_ms=2.0)

    return providers


def build_kernel_from_settings(
    settings: Settings | None = None,
    *,
    http_client: httpx.AsyncClient | None = None,
) -> AIKernel:
    """Create a ready-to-use AIKernel wired with configured (or mock) providers."""
    resolved = settings or Settings()
    providers = build_providers_from_settings(resolved, http_client=http_client)
    catalog_path = Path(resolved.models_catalog_path)
    registry = create_default_registry(catalog_path if catalog_path.is_file() else None)
    return AIKernel(providers=providers, registry=registry, cache=TTLResponseCache())
