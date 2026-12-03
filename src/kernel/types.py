"""Core data contracts shared across the AI Orchestration Kernel.

All kernel modules (Router, Provider, Orchestrator, API) communicate using
these models. Must remain completely independent of FastAPI (see ADR-001).
"""

from __future__ import annotations

from enum import StrEnum
from uuid import uuid4

from pydantic import BaseModel, Field


class Role(StrEnum):
    """Chat message roles."""

    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


class RoutingStrategy(StrEnum):
    """Execution priority selected by the caller."""

    AUTO = "auto"  # Balanced automatic selection
    QUALITY = "quality"  # Highest capability / reasoning quality
    FAST = "fast"  # Lowest latency
    ECONOMY = "economy"  # Lowest cost
    SYNTHESIZE = "synthesize"  # Parallel multi-model execution + synthesis


class TaskCategory(StrEnum):
    """Task types detected by the Task Analyzer."""

    CODING = "coding"
    REASONING = "reasoning"
    ANALYSIS = "analysis"
    CREATIVE = "creative"
    FAST_QA = "fast_qa"
    MATH = "math"
    GENERAL = "general"


class Message(BaseModel):
    """A single chat message."""

    role: Role
    content: str = Field(min_length=1)


class UsageMetrics(BaseModel):
    """Aggregated token, cost, and latency metrics for a kernel execution.

    Forms the foundation for future SaaS metering, quotas, and billing.
    """

    input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=0, ge=0)
    estimated_cost_usd: float = Field(default=0.0, ge=0.0)
    latency_ms: float = Field(default=0.0, ge=0.0)

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


class RoutingDecision(BaseModel):
    """Transparent explanation of how the router selected model(s)."""

    task_category: TaskCategory
    strategy: RoutingStrategy
    selected_models: list[str] = Field(min_length=1)
    reason: str
    scores: dict[str, float] = Field(default_factory=dict)
    fallback_used: bool = False


# =============================================================================
# YOUR TURN (Pair Programming)
# Complete KernelRequest and KernelResponse below following the TODO notes.
# When done, run `pytest` and `ruff check .` to verify your implementation!
# =============================================================================


class KernelRequest(BaseModel):
    """Standard request contract entering the kernel."""

    messages: list[Message] = Field(min_length=1)
    strategy: RoutingStrategy = RoutingStrategy.AUTO
    request_id: str = Field(default_factory=lambda: uuid4().hex)
    tenant_id: str | None = None
    user_id: str | None = None
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int | None = Field(default=None, gt=0)

    @property
    def last_user_message(self) -> str:
        for msg in reversed(self.messages):
            if msg.role == Role.USER:
                return msg.content
        return ""


class KernelResponse(BaseModel):
    request_id: str
    content: str
    decision: RoutingDecision
    usage: UsageMetrics = Field(default_factory=UsageMetrics)
    contributing_models: list[str] = Field(default_factory=list)
