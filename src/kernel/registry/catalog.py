"""Model capability catalog and registry.

Stores capability scores, latency class, context limits, and pricing metadata
for each registered model so the router can make data-driven decisions.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from kernel.types import TaskCategory


class ModelProfile(BaseModel):
    """Capability and operational profile of a single AI model."""

    model_id: str  # Unique ID, e.g. "openai/gpt-4o"
    provider: str  # Provider name, e.g. "openai"
    model_name: str  # Raw model name sent to the provider, e.g. "gpt-4o"
    capabilities: dict[TaskCategory, float] = Field(default_factory=dict)
    cost_per_1k_input: float = Field(default=0.001, ge=0.0)
    cost_per_1k_output: float = Field(default=0.002, ge=0.0)
    speed_score: float = Field(default=0.7, ge=0.0, le=1.0)
    context_window: int = Field(default=128_000, gt=0)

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


def create_default_registry() -> ModelRegistry:
    """Create a starter registry with balanced multi-provider model profiles."""
    return ModelRegistry(
        models=[
            ModelProfile(
                model_id="openai/gpt-4o",
                provider="openai",
                model_name="gpt-4o",
                capabilities={
                    TaskCategory.CODING: 0.92,
                    TaskCategory.REASONING: 0.90,
                    TaskCategory.ANALYSIS: 0.91,
                    TaskCategory.CREATIVE: 0.88,
                    TaskCategory.FAST_QA: 0.82,
                    TaskCategory.MATH: 0.89,
                    TaskCategory.GENERAL: 0.90,
                },
                cost_per_1k_input=0.0025,
                cost_per_1k_output=0.0100,
                speed_score=0.75,
                context_window=128_000,
            ),
            ModelProfile(
                model_id="anthropic/claude-3.5-sonnet",
                provider="anthropic",
                model_name="claude-3-5-sonnet-latest",
                capabilities={
                    TaskCategory.CODING: 0.96,
                    TaskCategory.REASONING: 0.93,
                    TaskCategory.ANALYSIS: 0.94,
                    TaskCategory.CREATIVE: 0.92,
                    TaskCategory.FAST_QA: 0.78,
                    TaskCategory.MATH: 0.88,
                    TaskCategory.GENERAL: 0.92,
                },
                cost_per_1k_input=0.0030,
                cost_per_1k_output=0.0150,
                speed_score=0.70,
                context_window=200_000,
            ),
            ModelProfile(
                model_id="gemini/gemini-2.5-flash",
                provider="gemini",
                model_name="gemini-2.5-flash",
                capabilities={
                    TaskCategory.CODING: 0.84,
                    TaskCategory.REASONING: 0.83,
                    TaskCategory.ANALYSIS: 0.85,
                    TaskCategory.CREATIVE: 0.82,
                    TaskCategory.FAST_QA: 0.95,
                    TaskCategory.MATH: 0.84,
                    TaskCategory.GENERAL: 0.85,
                },
                cost_per_1k_input=0.00015,
                cost_per_1k_output=0.00060,
                speed_score=0.96,
                context_window=1_000_000,
            ),
            ModelProfile(
                model_id="deepseek/deepseek-reasoner",
                provider="deepseek",
                model_name="deepseek-reasoner",
                capabilities={
                    TaskCategory.CODING: 0.90,
                    TaskCategory.REASONING: 0.95,
                    TaskCategory.ANALYSIS: 0.89,
                    TaskCategory.CREATIVE: 0.76,
                    TaskCategory.FAST_QA: 0.70,
                    TaskCategory.MATH: 0.96,
                    TaskCategory.GENERAL: 0.84,
                },
                cost_per_1k_input=0.00055,
                cost_per_1k_output=0.00219,
                speed_score=0.65,
                context_window=64_000,
            ),
        ]
    )
