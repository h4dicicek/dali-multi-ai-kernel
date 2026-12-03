"""Unit tests for core kernel data contracts (types.py)."""

import pytest
from pydantic import ValidationError

from kernel.types import (
    KernelRequest,
    KernelResponse,
    Message,
    Role,
    RoutingDecision,
    RoutingStrategy,
    TaskCategory,
    UsageMetrics,
)


def test_kernel_request_defaults_and_last_user_message() -> None:
    req = KernelRequest(
        messages=[
            Message(role=Role.SYSTEM, content="You are a helpful assistant."),
            Message(role=Role.USER, content="First question"),
            Message(role=Role.ASSISTANT, content="First answer"),
            Message(role=Role.USER, content="What is async in Python?"),
        ]
    )

    assert req.strategy == RoutingStrategy.AUTO
    assert len(req.request_id) == 32
    assert req.tenant_id is None
    assert req.user_id is None
    assert req.temperature == 0.7
    assert req.max_tokens is None
    assert req.last_user_message == "What is async in Python?"


def test_kernel_request_validation_errors() -> None:
    # Empty message list should be rejected
    with pytest.raises(ValidationError):
        KernelRequest(messages=[])

    # Temperature cannot exceed 2.0
    with pytest.raises(ValidationError):
        KernelRequest(
            messages=[Message(role=Role.USER, content="Hello")],
            temperature=2.5,
        )

    # max_tokens must be greater than 0
    with pytest.raises(ValidationError):
        KernelRequest(
            messages=[Message(role=Role.USER, content="Hello")],
            max_tokens=0,
        )


def test_kernel_response_structure() -> None:
    decision = RoutingDecision(
        task_category=TaskCategory.CODING,
        strategy=RoutingStrategy.SYNTHESIZE,
        selected_models=["openai/gpt-4o", "anthropic/claude-3.5-sonnet"],
        reason="Selected multi-model synthesis for a complex coding task.",
        scores={"openai/gpt-4o": 0.92, "anthropic/claude-3.5-sonnet": 0.95},
    )
    usage = UsageMetrics(
        input_tokens=120,
        output_tokens=300,
        estimated_cost_usd=0.004,
        latency_ms=850.0,
    )

    resp = KernelResponse(
        request_id="req123",
        content="Synthesized answer.",
        decision=decision,
        usage=usage,
        contributing_models=["openai/gpt-4o", "anthropic/claude-3.5-sonnet"],
    )

    assert resp.request_id == "req123"
    assert resp.usage.total_tokens == 420
    assert resp.decision.fallback_used is False
    assert len(resp.contributing_models) == 2
