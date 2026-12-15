"""HTTP request and response schemas for the FastAPI layer.

Kept strictly separate from kernel internals (see ADR-001).
"""

from __future__ import annotations

import time
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from kernel.types import (
    Attachment,
    CandidateDraft,
    Message,
    RoutingDecision,
    RoutingStrategy,
    UsageMetrics,
)
from saas import ChatMessageRecord, ConversationRecord


class HealthResponse(BaseModel):
    """System and provider health status."""

    status: str = "ok"
    providers: dict[str, str] = Field(default_factory=dict)
    cache_entries: int = 0
    model_count: int = 0


class ModelInfo(BaseModel):
    """Public summary of a registered model."""

    id: str
    provider: str
    speed_score: float
    cost_efficiency: float
    context_window: int
    supports_vision: bool = False
    supports_pdf: bool = False
    avg_latency_ms: float | None = None


class ModelsListResponse(BaseModel):
    """List of available models."""

    object: Literal["list"] = "list"
    data: list[ModelInfo]


class OrchestrateRequest(BaseModel):
    """Native smart orchestration request."""

    messages: list[Message] = Field(min_length=1, max_length=100)
    strategy: RoutingStrategy = RoutingStrategy.AUTO
    tenant_id: str | None = Field(default=None, max_length=64)
    user_id: str | None = Field(default=None, max_length=64)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int | None = Field(default=None, gt=0, le=8192)


class OrchestrateResponse(BaseModel):
    """Native orchestration response with full routing transparency and metrics."""

    request_id: str
    content: str
    decision: RoutingDecision
    usage: UsageMetrics
    contributing_models: list[str]
    candidates: list[CandidateDraft] = Field(default_factory=list)


# --- OpenAI-Compatible /v1/chat/completions Schemas ---


class OpenAIChatMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str | list[dict[str, Any]]

    @field_validator("content")
    @classmethod
    def _validate_content(cls, value: str | list[dict[str, Any]]) -> str | list[dict[str, Any]]:
        if isinstance(value, str):
            if not (1 <= len(value) <= 32_000):
                raise ValueError("Message content must be between 1 and 32,000 characters.")
        elif not value or len(value) > 16:
            raise ValueError("Multimodal content array must contain between 1 and 16 parts.")
        return value


class OpenAIChatRequest(BaseModel):
    """OpenAI-compatible chat completions request.

    Supports virtual routing models: 'auto', 'auto:quality', 'auto:fast',
    'auto:economy', and 'auto:synthesize'.
    """

    model: str = Field(default="auto", max_length=64)
    messages: list[OpenAIChatMessage] = Field(min_length=1, max_length=100)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int | None = Field(default=None, gt=0, le=8192)
    stream: bool = False
    user: str | None = Field(default=None, max_length=64)


class OpenAIChatChoice(BaseModel):
    index: int = 0
    message: OpenAIChatMessage
    finish_reason: str = "stop"


class OpenAIUsage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class OpenAIChatResponse(BaseModel):
    id: str
    object: Literal["chat.completion"] = "chat.completion"
    created: int = Field(default_factory=lambda: int(time.time()))
    model: str
    choices: list[OpenAIChatChoice]
    usage: OpenAIUsage


# --- SaaS Admin & Key Management Schemas ---


class CreateAPIKeyRequest(BaseModel):
    tenant_id: str = Field(min_length=1, max_length=64)
    name: str = Field(default="default", min_length=1, max_length=64)
    rate_limit_per_minute: int = Field(default=60, gt=0, le=10_000)
    monthly_budget_usd: float | None = Field(default=None, gt=0)


class CreateAPIKeyResponse(BaseModel):
    key_id: str
    tenant_id: str
    name: str
    api_key: str  # Shown only once upon creation
    rate_limit_per_minute: int
    monthly_budget_usd: float | None = None
    created_at: str


class RevokeAPIKeyResponse(BaseModel):
    key_id: str
    revoked: bool


# --- Workspace Projects & Persistent Conversations Schemas ---


class CreateProjectRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    description: str = Field(default="", max_length=300)
    system_prompt: str = Field(default="", max_length=4000)


class UpdateProjectRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    description: str = Field(default="", max_length=300)
    system_prompt: str = Field(default="", max_length=4000)


class ImportedMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=32_000)
    models: str = Field(default="", max_length=256)
    task_category: str = Field(default="", max_length=64)
    execution_mode: str = Field(default="", max_length=32)


class ImportedConversation(BaseModel):
    title: str = Field(default="Imported Chat", min_length=1, max_length=120)
    messages: list[ImportedMessage] = Field(default_factory=list, max_length=200)


class ImportProjectRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    description: str = Field(default="", max_length=300)
    system_prompt: str = Field(default="", max_length=4000)
    conversations: list[ImportedConversation] = Field(default_factory=list, max_length=50)


class CreateConversationRequest(BaseModel):
    title: str = Field(default="New Chat", min_length=1, max_length=120)
    project_id: str | None = Field(default=None, max_length=64)


class RenameConversationRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=120)
    is_pinned: bool | None = None

    @model_validator(mode="after")
    def _ensure_at_least_one_field(self) -> RenameConversationRequest:
        if self.title is None and self.is_pinned is None:
            raise ValueError("Provide at least one of 'title' or 'is_pinned'.")
        return self


class RegenerateRequest(BaseModel):
    strategy: RoutingStrategy = RoutingStrategy.AUTO
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int | None = Field(default=None, gt=0, le=8192)


class ConversationDetailResponse(BaseModel):
    conversation: ConversationRecord
    messages: list[ChatMessageRecord]


class SendMessageRequest(BaseModel):
    content: str = Field(min_length=1, max_length=32_000)
    attachments: list[Attachment] = Field(default_factory=list, max_length=4)
    strategy: RoutingStrategy = RoutingStrategy.AUTO
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int | None = Field(default=None, gt=0, le=8192)


class SendMessageResponse(BaseModel):
    conversation: ConversationRecord
    user_message: ChatMessageRecord
    assistant_message: ChatMessageRecord
    decision: RoutingDecision
    usage: UsageMetrics
    candidates: list[CandidateDraft] = Field(default_factory=list)
