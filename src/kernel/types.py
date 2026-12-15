"""Core data contracts shared across the AI Orchestration Kernel.

All kernel modules (Router, Provider, Orchestrator, API) communicate using
these models. Must remain completely independent of FastAPI (see ADR-001).
"""

from __future__ import annotations

from enum import StrEnum
from typing import Literal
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
    CRITIC = "critic"  # Producer generates draft, second provider critiques & refines


class TaskCategory(StrEnum):
    """Task types detected by the Task Analyzer."""

    CODING = "coding"
    REASONING = "reasoning"
    ANALYSIS = "analysis"
    CREATIVE = "creative"
    FAST_QA = "fast_qa"
    MATH = "math"
    GENERAL = "general"


class Attachment(BaseModel):
    """A file or image attached to a chat message."""

    name: str = Field(min_length=1, max_length=255)
    mime_type: str = Field(min_length=3, max_length=128)
    kind: Literal["image", "document"] = "document"
    data_base64: str | None = Field(default=None, max_length=7_000_000)
    text_content: str | None = Field(default=None, max_length=100_000)


class Message(BaseModel):
    """A single chat message."""

    role: Role
    content: str = Field(min_length=1, max_length=32_000)
    attachments: list[Attachment] = Field(default_factory=list, max_length=4)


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
    execution_mode: str = "single"  # "single", "synthesize", or "critic"
    selected_models: list[str] = Field(min_length=1)
    reason: str
    scores: dict[str, float] = Field(default_factory=dict)
    fallback_used: bool = False


class KernelRequest(BaseModel):
    """Standard request contract entering the kernel."""

    messages: list[Message] = Field(min_length=1, max_length=100)
    strategy: RoutingStrategy = RoutingStrategy.AUTO
    preferred_model: str | None = Field(default=None, max_length=128)
    request_id: str = Field(default_factory=lambda: uuid4().hex)
    tenant_id: str | None = None
    user_id: str | None = None
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int | None = Field(default=None, gt=0, le=8192)

    @property
    def last_user_message(self) -> str:
        for msg in reversed(self.messages):
            if msg.role == Role.USER:
                return msg.content
        return ""


class CandidateDraft(BaseModel):
    """Intermediate candidate or draft output captured during synthesis or critic runs."""

    model: str
    role_label: str = "candidate"  # "candidate", "producer_draft", or "critic_refined"
    content: str
    latency_ms: float = 0.0


class KernelResponse(BaseModel):
    request_id: str
    content: str
    decision: RoutingDecision
    usage: UsageMetrics = Field(default_factory=UsageMetrics)
    contributing_models: list[str] = Field(default_factory=list)
    candidates: list[CandidateDraft] = Field(default_factory=list)
