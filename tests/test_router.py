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
    assert decision.selected_models == ["anthropic/claude-3.5-sonnet"]
    assert "anthropic/claude-3.5-sonnet" in decision.scores


def test_smart_router_picks_fast_and_economy_models() -> None:
    router = SmartRouter(registry=create_default_registry())

    fast_decision = router.route(_req("What is DNS?", RoutingStrategy.FAST))
    assert fast_decision.selected_models == ["gemini/gemini-2.5-flash"]

    econ_decision = router.route(_req("What is DNS?", RoutingStrategy.ECONOMY))
    assert econ_decision.selected_models == ["gemini/gemini-2.5-flash"]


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

    assert "anthropic/claude-3.5-sonnet" not in decision.selected_models
    assert "anthropic/claude-3.5-sonnet" not in decision.scores
    assert len(decision.selected_models) == 1


def test_smart_router_raises_when_no_models_available() -> None:
    router = SmartRouter(registry=create_default_registry())

    with pytest.raises(RuntimeError, match="No available models"):
        router.route(_req("Hello"), available_providers={"nonexistent"})
