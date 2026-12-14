"""Model capability catalog and registry.

Stores capability scores, latency class, context limits, and pricing metadata
for each registered model so the router can make data-driven decisions.
Models can be loaded from an external JSON file (e.g. `models.json`) without
modifying Python code.
"""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel, Field

from kernel.types import TaskCategory

_DEFAULT_CATALOG_PATH = Path(__file__).resolve().parents[3] / "models.json"


class ModelProfile(BaseModel):
    """Capability and operational profile of a single AI model."""

    model_id: str  # Unique ID, e.g. "openai/gpt-6.2-sol"
    provider: str  # Provider name, e.g. "openai"
    model_name: str  # Raw model name sent to the provider, e.g. "gpt-6.2-sol"
    capabilities: dict[TaskCategory, float] = Field(default_factory=dict)
    cost_per_1k_input: float = Field(default=0.001, ge=0.0)
    cost_per_1k_output: float = Field(default=0.002, ge=0.0)
    speed_score: float = Field(default=0.7, ge=0.0, le=1.0)
    context_window: int = Field(default=128_000, gt=0)
    supports_vision: bool = False
    supports_pdf: bool = False

    def capability_for(self, category: TaskCategory) -> float:
        """Return capability score (0.0-1.0) for a task category, defaulting to GENERAL."""
        if category in self.capabilities:
            return self.capabilities[category]
        return self.capabilities.get(TaskCategory.GENERAL, 0.5)

    @property
    def cost_efficiency(self) -> float:
        """Normalized cost efficiency score (0.0 = expensive, 1.0 = very cheap)."""
        avg_cost = (self.cost_per_1k_input + self.cost_per_1k_output) / 2.0
        # Smooth inverse curve: $0.0001 -> ~0.99, $0.005 -> ~0.67, $0.02 -> ~0.33
        return round(1.0 / (1.0 + avg_cost * 100.0), 4)

    def estimate_cost(self, input_tokens: int, output_tokens: int) -> float:
        return round(
            (input_tokens / 1000.0) * self.cost_per_1k_input
            + (output_tokens / 1000.0) * self.cost_per_1k_output,
            6,
        )


class ModelRegistry:
    """In-memory catalog of available models and their capability profiles."""

    def __init__(self, models: list[ModelProfile] | None = None) -> None:
        self._models: dict[str, ModelProfile] = {}
        for profile in models or []:
            self.register(profile)

    def register(self, profile: ModelProfile) -> None:
        """Register or update a model profile."""
        self._models[profile.model_id] = profile

    def get(self, model_id: str) -> ModelProfile | None:
        """Look up a model profile by its unique model_id."""
        return self._models.get(model_id)

    def list_models(self, provider: str | None = None) -> list[ModelProfile]:
        """Return all registered models, optionally filtered by provider."""
        models = list(self._models.values())
        if provider is not None:
            return [m for m in models if m.provider == provider]
        return models

    @classmethod
    def from_json(cls, path: str | Path) -> ModelRegistry:
        """Load and validate model profiles from a JSON catalog file."""
        catalog_path = Path(path)
        raw = json.loads(catalog_path.read_text(encoding="utf-8"))
        entries = raw["models"] if isinstance(raw, dict) else raw
        profiles = [ModelProfile.model_validate(item) for item in entries]
        return cls(models=profiles)


def create_default_registry(catalog_path: str | Path | None = None) -> ModelRegistry:
    """Load the model registry from `models.json` (or a custom path if provided)."""
    target = Path(catalog_path) if catalog_path is not None else _DEFAULT_CATALOG_PATH
    if target.is_file():
        return ModelRegistry.from_json(target)

    # Minimal fallback if models.json is not present in the current runtime environment
    return ModelRegistry(
        models=[
            ModelProfile(
                model_id="openai/gpt-6.2-sol",
                provider="openai",
                model_name="gpt-6.2-sol",
                capabilities={TaskCategory.GENERAL: 0.93, TaskCategory.CODING: 0.94},
                cost_per_1k_input=0.0025,
                cost_per_1k_output=0.01,
                speed_score=0.78,
                context_window=1_050_000,
                supports_vision=True,
                supports_pdf=True,
            ),
            ModelProfile(
                model_id="anthropic/claude-opus-5-5",
                provider="anthropic",
                model_name="claude-opus-5-5",
                capabilities={TaskCategory.GENERAL: 0.95, TaskCategory.CODING: 0.97},
                cost_per_1k_input=0.005,
                cost_per_1k_output=0.025,
                speed_score=0.68,
                context_window=1_000_000,
                supports_vision=True,
                supports_pdf=True,
            ),
            ModelProfile(
                model_id="gemini/gemini-4-hydrogen",
                provider="gemini",
                model_name="gemini-4-hydrogen",
                capabilities={TaskCategory.GENERAL: 0.87, TaskCategory.FAST_QA: 0.96},
                cost_per_1k_input=0.00015,
                cost_per_1k_output=0.0006,
                speed_score=0.97,
                context_window=1_000_000,
            ),
            ModelProfile(
                model_id="deepseek/deepseek-v4-pro",
                provider="deepseek",
                model_name="deepseek-v4-pro",
                capabilities={TaskCategory.GENERAL: 0.88, TaskCategory.MATH: 0.97},
                cost_per_1k_input=0.00055,
                cost_per_1k_output=0.0022,
                speed_score=0.70,
                context_window=1_000_000,
            ),
        ]
    )
