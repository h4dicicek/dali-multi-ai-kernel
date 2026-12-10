"""Tests for true zero-choice AUTO orchestration gear shifting."""

from kernel.orchestrator import AIKernel
from kernel.providers import MockProvider
from kernel.types import KernelRequest, Message, Role, RoutingStrategy, TaskCategory


def _providers() -> dict[str, MockProvider]:
    return {
        "openai": MockProvider(name="openai", latency_ms=1.0),
        "anthropic": MockProvider(name="anthropic", latency_ms=1.0),
        "gemini": MockProvider(name="gemini", latency_ms=1.0),
        "deepseek": MockProvider(name="deepseek", latency_ms=1.0),
    }


async def test_auto_uses_single_fast_model_for_simple_qa() -> None:
    kernel = AIKernel(providers=_providers())
    resp = await kernel.execute(
        KernelRequest(
            messages=[Message(role=Role.USER, content="What is the capital of Japan?")],
            strategy=RoutingStrategy.AUTO,
        )
    )

    assert resp.decision.task_category == TaskCategory.FAST_QA
    assert resp.decision.execution_mode == "single"
    assert len(resp.contributing_models) == 1


async def test_auto_shifts_to_critic_for_complex_coding() -> None:
    kernel = AIKernel(providers=_providers())
    prompt = (
        "Refactor this Python FastAPI async SQL algorithm and debug the concurrency bug "
        "in our class function while optimizing the database import and docker deployment "
        "pipeline step by step with clean error handling and retry logic."
    )
    resp = await kernel.execute(
        KernelRequest(
            messages=[Message(role=Role.USER, content=prompt)],
            strategy=RoutingStrategy.AUTO,
        )
    )

    assert resp.decision.task_category == TaskCategory.CODING
    assert resp.decision.execution_mode == "critic"
    assert len(resp.contributing_models) == 2


async def test_auto_shifts_to_synthesize_for_complex_architecture() -> None:
    kernel = AIKernel(providers=_providers())
    prompt = (
        "Compare microservices vs modular monolith architecture trade-offs and design "
        "a scalable multi-tenant SaaS strategy with pros and cons and evaluate step by step "
        "why one approach works better for a growing engineering team."
    )
    resp = await kernel.execute(
        KernelRequest(
            messages=[Message(role=Role.USER, content=prompt)],
            strategy=RoutingStrategy.AUTO,
        )
    )

    assert resp.decision.task_category == TaskCategory.REASONING
    assert resp.decision.execution_mode == "synthesize"
    assert len(resp.contributing_models) == 2
