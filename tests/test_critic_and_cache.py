"""Unit tests for Critic-Refiner orchestration mode and TTLResponseCache."""

import time

from kernel.cache import TTLResponseCache
from kernel.orchestrator import AIKernel
from kernel.providers import MockProvider, ProviderTimeoutError
from kernel.types import KernelRequest, Message, Role, RoutingStrategy


def _req(prompt: str, strategy: RoutingStrategy = RoutingStrategy.AUTO) -> KernelRequest:
    return KernelRequest(
        messages=[Message(role=Role.USER, content=prompt)],
        strategy=strategy,
    )


def _providers(*, fail_provider: str | None = None) -> dict[str, MockProvider]:
    providers: dict[str, MockProvider] = {}
    for name in ("openai", "anthropic", "gemini", "deepseek"):
        err = ProviderTimeoutError(name, "timeout") if name == fail_provider else None
        providers[name] = MockProvider(name=name, latency_ms=1.0, fail_with=err)
    return providers


async def test_critic_refiner_uses_two_distinct_providers() -> None:
    kernel = AIKernel(providers=_providers())
    resp = await kernel.execute(
        _req(
            "Write a Python algorithm to debug a FastAPI endpoint and verify edge cases",
            RoutingStrategy.CRITIC,
        )
    )

    assert resp.decision.strategy == RoutingStrategy.CRITIC
    assert resp.decision.fallback_used is False
    assert len(resp.contributing_models) == 2
    providers = {m.split("/")[0] for m in resp.contributing_models}
    assert len(providers) == 2
    # Both producer draft and critic refinement usage were aggregated
    assert resp.usage.estimated_cost_usd >= 0.0002


async def test_critic_refiner_falls_back_to_draft_when_critic_fails() -> None:
    # Fail every provider except the #1 producer so no critic is reachable
    base_kernel = AIKernel(providers=_providers())
    req = _req("Refactor this Python FastAPI function and debug the bug", RoutingStrategy.CRITIC)
    decision = base_kernel.router.route(
        req, available_providers={"openai", "anthropic", "gemini", "deepseek"}
    )
    producer_provider = decision.selected_models[0].split("/")[0]

    providers = {
        name: MockProvider(
            name=name,
            latency_ms=1.0,
            fail_with=None if name == producer_provider else ProviderTimeoutError(name, "timeout"),
        )
        for name in ("openai", "anthropic", "gemini", "deepseek")
    }
    kernel = AIKernel(providers=providers)
    resp = await kernel.execute(req)

    # Producer succeeded, all critics failed -> gracefully returned producer's draft
    assert resp.decision.fallback_used is True
    assert len(resp.contributing_models) == 1
    assert len(resp.content) > 0


async def test_ttl_response_cache_hit_expiry_and_eviction() -> None:
    cache = TTLResponseCache(ttl_seconds=0.05, max_size=2)
    kernel = AIKernel(providers=_providers(), cache=cache)

    req1 = _req("What is DNS?", RoutingStrategy.FAST)
    resp1 = await kernel.execute(req1)
    assert "[cache hit]" not in resp1.decision.reason

    # Same prompt -> instant cache hit with $0 cost and 0ms latency
    req2 = _req("What is DNS?", RoutingStrategy.FAST)
    resp2 = await kernel.execute(req2)
    assert resp2.request_id == req2.request_id
    assert "[cache hit]" in resp2.decision.reason
    assert resp2.usage.estimated_cost_usd == 0.0
    assert resp2.usage.latency_ms == 0.0

    # After TTL expires -> cache miss
    time.sleep(0.06)
    resp3 = await kernel.execute(_req("What is DNS?", RoutingStrategy.FAST))
    assert "[cache hit]" not in resp3.decision.reason

    # Eviction when max_size=2 is exceeded
    await kernel.execute(_req("Question 2", RoutingStrategy.FAST))
    await kernel.execute(_req("Question 3", RoutingStrategy.FAST))
    assert cache.get(cache.make_key(req1)) is None
