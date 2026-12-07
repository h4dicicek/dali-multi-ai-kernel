"""Unit tests for TaskAnalyzer and SmartRouter."""

import pytest

from kernel.registry import CircuitBreaker, create_default_registry
from kernel.router import SmartRouter, TaskAnalyzer
from kernel.types import KernelRequest, Message, Role, RoutingStrategy, TaskCategory


def _req(prompt: str, strategy: RoutingStrategy = RoutingStrategy.AUTO) -> KernelRequest:
    return KernelRequest(
        messages=[Message(role=Role.USER, content=prompt)],
        strategy=strategy,
    )


def test_task_analyzer_detects_coding_math_and_fast_qa() -> None:
    analyzer = TaskAnalyzer()

    coding = analyzer.analyze(_req("Refactor this Python FastAPI bug in my function"))
    assert coding.category == TaskCategory.CODING

    math = analyzer.analyze(_req("Solve for x in the equation 3 * 4 + 2 = 14"))
    assert math.category == TaskCategory.MATH

    qa = analyzer.analyze(_req("What is the capital of Japan?"))
    assert qa.category == TaskCategory.FAST_QA


def test_smart_router_picks_top_coding_model_in_quality_mode() -> None:
    router = SmartRouter(registry=create_default_registry())
    decision = router.route(
        _req("Write a Python algorithm to debug a FastAPI endpoint", RoutingStrategy.QUALITY)
    )

    assert decision.task_category == TaskCategory.CODING
    assert decision.selected_models[0].startswith("anthropic/")
    assert decision.selected_models[0] in decision.scores


def test_smart_router_picks_fast_and_economy_models() -> None:
    registry = create_default_registry()
    router = SmartRouter(registry=registry)

    fast_decision = router.route(_req("What is DNS?", RoutingStrategy.FAST))
    fast_profile = registry.get(fast_decision.selected_models[0])
    assert fast_profile is not None
    assert fast_profile.speed_score >= 0.9

    econ_decision = router.route(_req("What is DNS?", RoutingStrategy.ECONOMY))
    econ_profile = registry.get(econ_decision.selected_models[0])
    assert econ_profile is not None
    assert econ_profile.cost_efficiency >= 0.9


def test_smart_router_synthesize_picks_distinct_providers() -> None:
    router = SmartRouter(registry=create_default_registry())
    decision = router.route(
        _req(
            "Design a scalable microservices architecture and compare trade-offs",
            RoutingStrategy.SYNTHESIZE,
        ),
        synthesis_count=2,
    )

    assert len(decision.selected_models) == 2
    providers = {model_id.split("/")[0] for model_id in decision.selected_models}
    assert len(providers) == 2


def test_smart_router_skips_provider_with_open_circuit_breaker() -> None:
    cb = CircuitBreaker(failure_threshold=1, recovery_timeout_seconds=60.0)
    cb.record_failure("anthropic")  # Trip anthropic circuit breaker

    router = SmartRouter(registry=create_default_registry(), circuit_breaker=cb)
    decision = router.route(
        _req("Refactor this Python function and fix the bug", RoutingStrategy.QUALITY)
    )

    assert not any(m.startswith("anthropic/") for m in decision.selected_models)
    assert not any(m.startswith("anthropic/") for m in decision.scores)
    assert len(decision.selected_models) == 1


def test_smart_router_raises_when_no_models_available() -> None:
    router = SmartRouter(registry=create_default_registry())

    with pytest.raises(RuntimeError, match="No available models"):
        router.route(_req("Hello"), available_providers={"nonexistent"})
