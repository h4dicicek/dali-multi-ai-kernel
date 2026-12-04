"""Unit tests for ModelRegistry and CircuitBreaker."""

import time

from kernel.registry import (
    CircuitBreaker,
    CircuitState,
    ModelProfile,
    ModelRegistry,
    create_default_registry,
)
from kernel.types import TaskCategory


def test_default_registry_contains_multi_provider_models() -> None:
    registry = create_default_registry()
    models = registry.list_models()

    assert len(models) >= 4
    providers = {m.provider for m in models}
    assert {"openai", "anthropic", "gemini", "deepseek"}.issubset(providers)

    claude = registry.get("anthropic/claude-3.5-sonnet")
    assert claude is not None
    assert claude.capability_for(TaskCategory.CODING) > 0.9


def test_registry_register_and_filter_by_provider() -> None:
    registry = ModelRegistry()
    profile = ModelProfile(
        model_id="ollama/llama3",
        provider="ollama",
        model_name="llama3",
        capabilities={TaskCategory.GENERAL: 0.8},
        cost_per_1k_input=0.0,
        cost_per_1k_output=0.0,
    )
    registry.register(profile)

    assert len(registry.list_models(provider="ollama")) == 1
    assert len(registry.list_models(provider="openai")) == 0
    assert profile.cost_efficiency == 1.0


def test_circuit_breaker_trips_after_threshold_and_recovers() -> None:
    cb = CircuitBreaker(failure_threshold=2, recovery_timeout_seconds=0.05)

    # Starts healthy (CLOSED)
    assert cb.state("openai") == CircuitState.CLOSED
    assert cb.is_available("openai") is True

    # 1st failure: still CLOSED
    cb.record_failure("openai")
    assert cb.state("openai") == CircuitState.CLOSED
    assert cb.is_available("openai") is True

    # 2nd failure: hits threshold -> OPEN (isolated)
    cb.record_failure("openai")
    assert cb.state("openai") == CircuitState.OPEN
    assert cb.is_available("openai") is False

    # Other providers remain unaffected
    assert cb.is_available("anthropic") is True

    # After cooldown expires -> HALF_OPEN (allows probe)
    time.sleep(0.06)
    assert cb.state("openai") == CircuitState.HALF_OPEN
    assert cb.is_available("openai") is True

    # Probe succeeds -> back to CLOSED
    cb.record_success("openai")
    assert cb.state("openai") == CircuitState.CLOSED
    assert cb.is_available("openai") is True
