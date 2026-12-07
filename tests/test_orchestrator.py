"""End-to-end unit tests for AIKernel orchestration, fallback, and multi-model synthesis."""

from kernel.orchestrator import AIKernel
from kernel.providers import MockProvider, ProviderRateLimitError, ProviderTimeoutError
from kernel.registry import CircuitBreaker, CircuitState
from kernel.types import KernelRequest, Message, Role, RoutingStrategy, TaskCategory


def _req(prompt: str, strategy: RoutingStrategy = RoutingStrategy.AUTO) -> KernelRequest:
    return KernelRequest(
        messages=[Message(role=Role.USER, content=prompt)],
        strategy=strategy,
    )


def _mock_providers(
    *,
    anthropic_error: Exception | None = None,
    openai_error: Exception | None = None,
) -> dict[str, MockProvider]:
    return {
        "openai": MockProvider(name="openai", latency_ms=1.0, fail_with=openai_error),  # type: ignore[arg-type]
        "anthropic": MockProvider(name="anthropic", latency_ms=1.0, fail_with=anthropic_error),  # type: ignore[arg-type]
        "gemini": MockProvider(name="gemini", latency_ms=1.0),
        "deepseek": MockProvider(name="deepseek", latency_ms=1.0),
    }


async def test_kernel_single_smart_routing() -> None:
    kernel = AIKernel(providers=_mock_providers())
    resp = await kernel.execute(
        _req("Refactor this Python FastAPI function and debug the bug", RoutingStrategy.QUALITY)
    )

    assert resp.decision.task_category == TaskCategory.CODING
    assert resp.decision.fallback_used is False
    assert resp.contributing_models[0].startswith("anthropic/")
    assert "anthropic" in resp.content
    assert resp.usage.total_tokens > 0


async def test_kernel_automatic_fallback_on_provider_failure() -> None:
    cb = CircuitBreaker(failure_threshold=1, recovery_timeout_seconds=60.0)
    providers = _mock_providers(anthropic_error=ProviderRateLimitError("anthropic", "429"))
    kernel = AIKernel(providers=providers, circuit_breaker=cb)

    resp = await kernel.execute(
        _req("Write a Python algorithm to debug a FastAPI endpoint", RoutingStrategy.QUALITY)
    )

    # Anthropic failed, kernel seamlessly fell back to the next best model
    assert resp.decision.fallback_used is True
    assert not resp.contributing_models[0].startswith("anthropic/")
    assert cb.state("anthropic") == CircuitState.OPEN


async def test_kernel_parallel_multi_model_synthesis() -> None:
    kernel = AIKernel(providers=_mock_providers())
    resp = await kernel.execute(
        _req(
            "Design a scalable SaaS architecture and compare trade-offs",
            RoutingStrategy.SYNTHESIZE,
        )
    )

    assert resp.decision.strategy == RoutingStrategy.SYNTHESIZE
    assert resp.decision.fallback_used is False
    assert len(resp.contributing_models) == 2
    # Distinct providers contributed to the synthesized answer
    providers = {m.split("/")[0] for m in resp.contributing_models}
    assert len(providers) == 2
    # Aggregated usage includes both parallel calls + synthesizer judge call
    assert resp.usage.estimated_cost_usd > 0.0002


async def test_kernel_synthesis_survives_partial_provider_failure() -> None:
    providers = _mock_providers()
    providers["deepseek"] = MockProvider(
        name="deepseek",
        latency_ms=1.0,
        fail_with=ProviderTimeoutError("deepseek", "timeout"),
    )
    kernel = AIKernel(providers=providers)

    resp = await kernel.execute(
        _req(
            "Compare microservices vs monolith architecture trade-offs",
            RoutingStrategy.SYNTHESIZE,
        )
    )

    # Even though one parallel model timed out, kernel still succeeds with the surviving one
    assert resp.decision.fallback_used is True
    assert len(resp.contributing_models) == 1
    assert len(resp.content) > 0
