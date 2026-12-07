"""Unit tests for ModelRegistry and CircuitBreaker."""

import json
import time
from pathlib import Path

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

    claude = registry.get("anthropic/claude-opus-5-5")
    assert claude is not None
    assert claude.capability_for(TaskCategory.CODING) > 0.9


def test_registry_loads_from_custom_json_file(tmp_path: Path) -> None:
    custom_catalog = tmp_path / "custom_models.json"
    custom_catalog.write_text(
        json.dumps(
            {
                "version": "test",
                "models": [
                    {
                        "model_id": "custom/my-model-v1",
                        "provider": "custom",
                        "model_name": "my-model-v1",
                        "capabilities": {"coding": 0.99, "general": 0.9},
                        "cost_per_1k_input": 0.001,
                        "cost_per_1k_output": 0.002,
                        "speed_score": 0.9,
                        "context_window": 256000,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    registry = ModelRegistry.from_json(custom_catalog)
    model = registry.get("custom/my-model-v1")
    assert model is not None
    assert model.capability_for(TaskCategory.CODING) == 0.99
    assert model.context_window == 256000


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
