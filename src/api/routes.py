"""FastAPI route definitions wrapping AIKernel and SaaS metering/auth."""

from __future__ import annotations

import json
import logging
from collections.abc import AsyncIterator
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse, StreamingResponse

from api.dependencies import TenantContext, require_admin, require_tenant
from api.schemas import (
    ConversationDetailResponse,
    CreateAPIKeyRequest,
    CreateAPIKeyResponse,
    CreateConversationRequest,
    CreateProjectRequest,
    HealthResponse,
    ImportProjectRequest,
    ModelInfo,
    ModelsListResponse,
    OpenAIChatChoice,
    OpenAIChatMessage,
    OpenAIChatRequest,
    OpenAIChatResponse,
    OpenAIUsage,
    OrchestrateRequest,
    OrchestrateResponse,
    RegenerateRequest,
    RenameConversationRequest,
    RevokeAPIKeyResponse,
    SendMessageRequest,
    SendMessageResponse,
    UpdateProjectRequest,
)
from api.streaming import stream_live_kernel_chunks
from kernel.discovery import discover_ollama_models
from kernel.orchestrator import AIKernel
from kernel.providers import ProviderError
from kernel.types import (
    Attachment,
    KernelRequest,
    KernelResponse,
    Message,
    Role,
    RoutingStrategy,
)
from saas import (
    ConversationRecord,
    ProjectRecord,
    SaaSStore,
    TenantKeyRecord,
    UsageRecord,
    UsageSummary,
)

logger = logging.getLogger("ai_kernel.api")

router = APIRouter()

_PLAYGROUND_HTML = Path(__file__).resolve().parent / "static" / "index.html"


@router.get("/", include_in_schema=False)
async def playground() -> FileResponse:
    """Serve the built-in Web Playground & Usage Dashboard."""
    return FileResponse(_PLAYGROUND_HTML)


_VIRTUAL_MODEL_TO_STRATEGY: dict[str, RoutingStrategy] = {
    "auto": RoutingStrategy.AUTO,
    "auto:auto": RoutingStrategy.AUTO,
    "auto:quality": RoutingStrategy.QUALITY,
    "auto:fast": RoutingStrategy.FAST,
    "auto:economy": RoutingStrategy.ECONOMY,
    "auto:synthesize": RoutingStrategy.SYNTHESIZE,
    "auto:critic": RoutingStrategy.CRITIC,
}


_ALLOWED_EXACT_MIMES: frozenset[str] = frozenset(
    {
        "image/png",
        "image/jpeg",
        "image/webp",
        "image/gif",
        "application/pdf",
        "application/json",
        "application/xml",
        "application/javascript",
        "application/x-yaml",
        "application/yaml",
    }
)


def _validate_attachments(attachments: list[Attachment]) -> None:
    """Enforce a strict MIME allowlist on uploaded attachments."""
    for att in attachments:
        mime = att.mime_type.lower().strip()
        if not (mime in _ALLOWED_EXACT_MIMES or mime.startswith("text/")):
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported attachment MIME type: {att.mime_type}",
            )


def _format_stored_user_content(content: str, attachments: list[Attachment]) -> str:
    """Append lightweight attachment filenames when persisting to SQLite."""
    if not attachments:
        return content
    names = ", ".join(a.name for a in attachments)
    return f"{content}\n\n[Attachments: {names}]"


def _parse_openai_message(msg: OpenAIChatMessage) -> Message:
    """Convert an OpenAI string or multimodal content array message into a kernel Message."""
    if isinstance(msg.content, str):
        return Message(role=Role(msg.role), content=msg.content)

    text_parts: list[str] = []
    attachments: list[Attachment] = []
    for idx, part in enumerate(msg.content):
        part_type = str(part.get("type", ""))
        if part_type == "text":
            txt = str(part.get("text", "")).strip()
            if txt:
                text_parts.append(txt)
        elif part_type == "image_url":
            raw_url = part.get("image_url", {})
            url = raw_url.get("url", "") if isinstance(raw_url, dict) else str(raw_url)
            if url.startswith("data:") and ";base64," in url:
                header, b64 = url.split(";base64,", 1)
                mime = header[5:].lower().strip()
                attachments.append(
                    Attachment(
                        name=f"image-{idx + 1}",
                        mime_type=mime,
                        kind="image",
                        data_base64=b64,
                    )
                )

    if len(attachments) > 4:
        raise HTTPException(status_code=400, detail="Maximum 4 attachments per message.")
    _validate_attachments(attachments)
    combined = "\n".join(text_parts).strip() or "Analyze the attached image(s)."
    return Message(role=Role(msg.role), content=combined[:32_000], attachments=attachments)


def _get_kernel(request: Request) -> AIKernel:
    """Retrieve the shared AIKernel instance attached to app.state."""
    return request.app.state.kernel  # type: ignore[no-any-return]


def _get_store(request: Request) -> SaaSStore:
    """Retrieve the shared SaaSStore instance attached to app.state."""
    return request.app.state.store  # type: ignore[no-any-return]


def _log_usage(store: SaaSStore, tenant_id: str, result: KernelResponse) -> None:
    """Persist execution usage metrics for SaaS metering."""
    store.record_usage(
        UsageRecord(
            request_id=result.request_id,
            tenant_id=tenant_id,
            task_category=result.decision.task_category.value,
            strategy=result.decision.strategy.value,
            models=",".join(result.contributing_models),
            input_tokens=result.usage.input_tokens,
            output_tokens=result.usage.output_tokens,
            estimated_cost_usd=result.usage.estimated_cost_usd,
            latency_ms=result.usage.latency_ms,
            fallback_used=result.decision.fallback_used,
        )
    )


@router.get("/health", response_model=HealthResponse, tags=["system"])
async def health(request: Request) -> HealthResponse:
    """Return service status and circuit-breaker state for every active provider."""
    kernel = _get_kernel(request)
    provider_states = {name: kernel.circuit_breaker.state(name).value for name in kernel.providers}
    cache_entries = len(kernel.cache._entries) if kernel.cache is not None else 0
    return HealthResponse(
        status="ok",
        providers=provider_states,
        cache_entries=cache_entries,
        model_count=len(kernel.registry.list_models()),
    )


@router.post("/v1/system/discover-ollama", tags=["system"])
async def trigger_ollama_discovery(
    request: Request,
    _tenant: TenantContext = Depends(require_tenant),  # noqa: B008
) -> dict[str, object]:
    """Probe local Ollama /api/tags and auto-register any newly installed models."""
    kernel = _get_kernel(request)
    base_url: str = getattr(request.app.state, "ollama_base_url", "") or ""
    if not base_url and "ollama" in kernel.providers:
        ollama_prov = kernel.providers["ollama"]
        base_url = getattr(ollama_prov, "base_url", "")
    discovered = await discover_ollama_models(
        base_url,
        kernel.registry,
        client=getattr(request.app.state, "http_client", None),
    )
    return {
        "configured": bool(base_url),
        "discovered": discovered,
        "total_ollama_models": len(kernel.registry.list_models(provider="ollama")),
    }


@router.get("/v1/models", response_model=ModelsListResponse, tags=["models"])
async def list_models(request: Request) -> ModelsListResponse:
    """List all models registered in the kernel catalog."""
    kernel = _get_kernel(request)
    items = [
        ModelInfo(
            id=m.model_id,
            provider=m.provider,
            speed_score=m.speed_score,
            cost_efficiency=m.cost_efficiency,
            context_window=m.context_window,
            supports_vision=m.supports_vision,
            supports_pdf=m.supports_pdf,
            avg_latency_ms=kernel.latency_tracker.get_ema_ms(m.model_id),
        )
        for m in kernel.registry.list_models()
    ]
    return ModelsListResponse(data=items)


@router.post("/v1/orchestrate", response_model=OrchestrateResponse, tags=["orchestration"])
async def orchestrate(
    payload: OrchestrateRequest,
    request: Request,
    tenant: TenantContext = Depends(require_tenant),  # noqa: B008
) -> OrchestrateResponse:
    kernel = _get_kernel(request)
    effective_tenant = (
        tenant.tenant_id if tenant.key_id else (payload.tenant_id or tenant.tenant_id)
    )
    kernel_req = KernelRequest(
        messages=payload.messages,
        strategy=payload.strategy,
        tenant_id=effective_tenant,
        user_id=payload.user_id,
        temperature=payload.temperature,
        max_tokens=payload.max_tokens,
    )
    try:
        result = await kernel.execute(kernel_req)
    except (ProviderError, RuntimeError) as exc:
        logger.warning("Orchestration failed [request_id=%s]: %s", kernel_req.request_id, exc)
        raise HTTPException(
            status_code=503,
            detail="Upstream AI providers are temporarily unavailable.",
        ) from exc

    _log_usage(_get_store(request), effective_tenant, result)

    return OrchestrateResponse(
        request_id=result.request_id,
        content=result.content,
        decision=result.decision,
        usage=result.usage,
        contributing_models=result.contributing_models,
        candidates=result.candidates,
    )


@router.post(
    "/v1/chat/completions",
    response_model=OpenAIChatResponse,
    tags=["openai-compatible"],
)
async def chat_completions(
    payload: OpenAIChatRequest,
    request: Request,
    tenant: TenantContext = Depends(require_tenant),  # noqa: B008
) -> OpenAIChatResponse | StreamingResponse:
    kernel = _get_kernel(request)
    raw_model = payload.model.strip()
    lowered_model = raw_model.lower()
    if lowered_model in _VIRTUAL_MODEL_TO_STRATEGY:
        strategy = _VIRTUAL_MODEL_TO_STRATEGY[lowered_model]
        preferred_model: str | None = None
    else:
        strategy = RoutingStrategy.AUTO
        preferred_model = raw_model

    messages = [_parse_openai_message(m) for m in payload.messages]
    kernel_req = KernelRequest(
        messages=messages,
        strategy=strategy,
        preferred_model=preferred_model,
        tenant_id=tenant.tenant_id,
        user_id=payload.user,
        temperature=payload.temperature,
        max_tokens=payload.max_tokens,
    )

    if payload.stream:
        try:
            preview = kernel.router.route(
                kernel_req, available_providers=set(kernel.providers.keys())
            )
        except RuntimeError as exc:
            logger.warning(
                "Stream pre-route failed [request_id=%s]: %s", kernel_req.request_id, exc
            )
            raise HTTPException(
                status_code=503,
                detail="Upstream AI providers are temporarily unavailable.",
            ) from exc

        store = _get_store(request)
        return StreamingResponse(
            stream_live_kernel_chunks(
                kernel,
                kernel_req,
                model_hint=",".join(preview.selected_models),
                on_complete=lambda res: _log_usage(store, tenant.tenant_id, res),
            ),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache"},
        )

    try:
        result = await kernel.execute(kernel_req)
    except (ProviderError, RuntimeError) as exc:
        logger.warning("Orchestration failed [request_id=%s]: %s", kernel_req.request_id, exc)
        raise HTTPException(
            status_code=503,
            detail="Upstream AI providers are temporarily unavailable.",
        ) from exc

    _log_usage(_get_store(request), tenant.tenant_id, result)

    return OpenAIChatResponse(
        id=f"chatcmpl-{result.request_id}",
        model=",".join(result.contributing_models),
        choices=[
            OpenAIChatChoice(message=OpenAIChatMessage(role="assistant", content=result.content))
        ],
        usage=OpenAIUsage(
            prompt_tokens=result.usage.input_tokens,
            completion_tokens=result.usage.output_tokens,
            total_tokens=result.usage.total_tokens,
        ),
    )


@router.get("/v1/usage", response_model=UsageSummary, tags=["saas"])
async def get_usage(
    request: Request,
    tenant: TenantContext = Depends(require_tenant),  # noqa: B008
) -> UsageSummary:
    """Return aggregated request, token, and cost metrics for the authenticated tenant."""
    return _get_store(request).get_usage_summary(tenant.tenant_id)


@router.get("/v1/usage/history", response_model=list[UsageRecord], tags=["saas"])
async def get_usage_history(
    request: Request,
    limit: int = Query(default=20, ge=1, le=100),
    tenant: TenantContext = Depends(require_tenant),  # noqa: B008
) -> list[UsageRecord]:
    """Return recent execution logs for the authenticated tenant, newest first."""
    return _get_store(request).get_usage_history(tenant.tenant_id, limit=limit)


@router.get(
    "/v1/admin/keys",
    response_model=list[TenantKeyRecord],
    tags=["admin"],
    dependencies=[Depends(require_admin)],
)
async def list_api_keys(
    request: Request,
    tenant_id: str | None = None,
) -> list[TenantKeyRecord]:
    """List tenant API key metadata (admin-only)."""
    return _get_store(request).list_api_keys(tenant_id=tenant_id)


@router.post(
    "/v1/admin/keys",
    response_model=CreateAPIKeyResponse,
    tags=["admin"],
    dependencies=[Depends(require_admin)],
)
async def create_api_key(payload: CreateAPIKeyRequest, request: Request) -> CreateAPIKeyResponse:
    """Issue a new API key for a tenant (admin-only)."""
    raw_key, record = _get_store(request).create_api_key(
        tenant_id=payload.tenant_id,
        name=payload.name,
        rate_limit_per_minute=payload.rate_limit_per_minute,
        monthly_budget_usd=payload.monthly_budget_usd,
    )
    return CreateAPIKeyResponse(
        key_id=record.key_id,
        tenant_id=record.tenant_id,
        name=record.name,
        api_key=raw_key,
        rate_limit_per_minute=record.rate_limit_per_minute,
        monthly_budget_usd=record.monthly_budget_usd,
        created_at=record.created_at,
    )


@router.delete(
    "/v1/admin/keys/{key_id}",
    response_model=RevokeAPIKeyResponse,
    tags=["admin"],
    dependencies=[Depends(require_admin)],
)
async def revoke_api_key(key_id: str, request: Request) -> RevokeAPIKeyResponse:
    """Revoke an existing tenant API key (admin-only)."""
    revoked = _get_store(request).revoke_api_key(key_id)
    if not revoked:
        raise HTTPException(status_code=404, detail="API key not found.")
    return RevokeAPIKeyResponse(key_id=key_id, revoked=True)


# --- Workspace Projects & Persistent Conversations ---


@router.get("/v1/projects", response_model=list[ProjectRecord], tags=["workspace"])
async def list_projects(
    request: Request,
    tenant: TenantContext = Depends(require_tenant),  # noqa: B008
) -> list[ProjectRecord]:
    """List all projects belonging to the authenticated tenant."""
    return _get_store(request).list_projects(tenant.tenant_id)


@router.post("/v1/projects", response_model=ProjectRecord, tags=["workspace"])
async def create_project(
    payload: CreateProjectRequest,
    request: Request,
    tenant: TenantContext = Depends(require_tenant),  # noqa: B008
) -> ProjectRecord:
    """Create a new project workspace with optional shared system instructions."""
    return _get_store(request).create_project(
        tenant_id=tenant.tenant_id,
        name=payload.name.strip(),
        description=payload.description.strip(),
        system_prompt=payload.system_prompt.strip(),
    )


@router.patch("/v1/projects/{project_id}", response_model=ProjectRecord, tags=["workspace"])
async def update_project(
    project_id: str,
    payload: UpdateProjectRequest,
    request: Request,
    tenant: TenantContext = Depends(require_tenant),  # noqa: B008
) -> ProjectRecord:
    """Update a project's name, description, and system prompt."""
    updated = _get_store(request).update_project(
        tenant_id=tenant.tenant_id,
        project_id=project_id,
        name=payload.name.strip(),
        description=payload.description.strip(),
        system_prompt=payload.system_prompt.strip(),
    )
    if updated is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    return updated


@router.delete("/v1/projects/{project_id}", tags=["workspace"])
async def delete_project(
    project_id: str,
    request: Request,
    tenant: TenantContext = Depends(require_tenant),  # noqa: B008
) -> dict[str, bool | str]:
    """Delete a project (detaches its conversations without deleting messages)."""
    deleted = _get_store(request).delete_project(tenant.tenant_id, project_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Project not found.")
    return {"project_id": project_id, "deleted": True}


@router.get("/v1/projects/{project_id}/export", tags=["workspace"])
async def export_project(
    project_id: str,
    request: Request,
    tenant: TenantContext = Depends(require_tenant),  # noqa: B008
) -> dict[str, object]:
    """Export a project together with all its conversations and messages as JSON."""
    store = _get_store(request)
    project = store.get_project(tenant.tenant_id, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")

    convs = store.list_conversations(tenant.tenant_id, project_id=project_id, limit=100)
    exported_convs = []
    for c in convs:
        msgs = store.get_chat_messages(tenant.tenant_id, c.conversation_id)
        exported_convs.append(
            {
                "title": c.title,
                "created_at": c.created_at,
                "messages": [
                    {
                        "role": m.role,
                        "content": m.content,
                        "models": m.models,
                        "task_category": m.task_category,
                        "execution_mode": m.execution_mode,
                        "created_at": m.created_at,
                    }
                    for m in msgs
                ],
            }
        )

    return {
        "format": "dali-project-v1",
        "name": project.name,
        "description": project.description,
        "system_prompt": project.system_prompt,
        "created_at": project.created_at,
        "conversations": exported_convs,
    }


@router.post("/v1/projects/import", response_model=ProjectRecord, tags=["workspace"])
async def import_project(
    payload: ImportProjectRequest,
    request: Request,
    tenant: TenantContext = Depends(require_tenant),  # noqa: B008
) -> ProjectRecord:
    """Import a previously exported Dali project JSON package."""
    store = _get_store(request)
    project = store.create_project(
        tenant_id=tenant.tenant_id,
        name=payload.name.strip(),
        description=payload.description.strip(),
        system_prompt=payload.system_prompt.strip(),
    )
    for conv_data in payload.conversations:
        conv = store.create_conversation(
            tenant_id=tenant.tenant_id,
            title=conv_data.title.strip(),
            project_id=project.project_id,
        )
        for msg in conv_data.messages:
            store.add_chat_message(
                tenant_id=tenant.tenant_id,
                conversation_id=conv.conversation_id,
                role=msg.role,
                content=msg.content,
                models=msg.models,
                task_category=msg.task_category,
                execution_mode=msg.execution_mode,
            )
    return project


@router.delete("/v1/conversations", tags=["workspace"])
async def delete_all_conversations(
    request: Request,
    project_id: str | None = None,
    tenant: TenantContext = Depends(require_tenant),  # noqa: B008
) -> dict[str, int]:
    """Delete all conversations for the tenant (or scoped to a single project)."""
    deleted_count = _get_store(request).delete_all_conversations(
        tenant.tenant_id, project_id=project_id
    )
    return {"deleted_count": deleted_count}


@router.get("/v1/conversations", response_model=list[ConversationRecord], tags=["workspace"])
async def list_conversations(
    request: Request,
    project_id: str | None = None,
    q: str | None = Query(default=None, max_length=120),
    limit: int = Query(default=50, ge=1, le=100),
    tenant: TenantContext = Depends(require_tenant),  # noqa: B008
) -> list[ConversationRecord]:
    """List or search persistent conversations, optionally filtered by project."""
    store = _get_store(request)
    if q and q.strip():
        return store.search_conversations(
            tenant.tenant_id, q.strip(), project_id=project_id, limit=limit
        )
    return store.list_conversations(tenant.tenant_id, project_id=project_id, limit=limit)


@router.patch(
    "/v1/conversations/{conversation_id}",
    response_model=ConversationRecord,
    tags=["workspace"],
)
async def rename_conversation(
    conversation_id: str,
    payload: RenameConversationRequest,
    request: Request,
    tenant: TenantContext = Depends(require_tenant),  # noqa: B008
) -> ConversationRecord:
    """Update an existing persistent conversation's title and/or pin status."""
    clean_title = payload.title.strip() if payload.title is not None else None
    updated = _get_store(request).update_conversation(
        tenant.tenant_id,
        conversation_id,
        title=clean_title,
        is_pinned=payload.is_pinned,
    )
    if updated is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return updated


@router.delete("/v1/conversations/{conversation_id}/last-turn", tags=["workspace"])
async def delete_conversation_last_turn(
    conversation_id: str,
    request: Request,
    tenant: TenantContext = Depends(require_tenant),  # noqa: B008
) -> dict[str, bool]:
    """Delete the last user turn (and trailing assistant reply) for edit-and-resubmit."""
    store = _get_store(request)
    if store.get_conversation(tenant.tenant_id, conversation_id) is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    removed = store.delete_last_turn(tenant.tenant_id, conversation_id)
    return {"removed": removed}


@router.post(
    "/v1/conversations/{conversation_id}/regenerate",
    response_model=SendMessageResponse,
    tags=["workspace"],
)
async def regenerate_last_response(
    conversation_id: str,
    payload: RegenerateRequest,
    request: Request,
    tenant: TenantContext = Depends(require_tenant),  # noqa: B008
) -> SendMessageResponse:
    """Drop the last assistant reply and regenerate a fresh response for the last user prompt."""
    store = _get_store(request)
    conv = store.get_conversation(tenant.tenant_id, conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    store.delete_last_assistant_message(tenant.tenant_id, conversation_id)
    history = store.get_chat_messages(tenant.tenant_id, conversation_id)
    user_messages = [m for m in history if m.role == "user"]
    if not user_messages:
        raise HTTPException(status_code=400, detail="No user message found to regenerate.")

    kernel_messages: list[Message] = []
    if conv.project_id:
        project = store.get_project(tenant.tenant_id, conv.project_id)
        if project and project.system_prompt:
            kernel_messages.append(Message(role=Role.SYSTEM, content=project.system_prompt))

    for item in history[-20:]:
        hist_atts = [Attachment.model_validate(a) for a in item.attachments[:4]]
        kernel_messages.append(
            Message(role=Role(item.role), content=item.content, attachments=hist_atts)
        )

    kernel_req = KernelRequest(
        messages=kernel_messages,
        strategy=payload.strategy,
        tenant_id=tenant.tenant_id,
        temperature=payload.temperature,
        max_tokens=payload.max_tokens,
    )
    try:
        result = await _get_kernel(request).execute(kernel_req)
    except (ProviderError, RuntimeError) as exc:
        logger.warning("Regenerate failed [request_id=%s]: %s", kernel_req.request_id, exc)
        raise HTTPException(
            status_code=503,
            detail="Upstream AI providers are temporarily unavailable.",
        ) from exc

    assistant_msg = store.add_chat_message(
        tenant_id=tenant.tenant_id,
        conversation_id=conversation_id,
        role="assistant",
        content=result.content,
        models=",".join(result.contributing_models),
        task_category=result.decision.task_category.value,
        execution_mode=result.decision.execution_mode,
        cost_usd=result.usage.estimated_cost_usd,
        latency_ms=result.usage.latency_ms,
        candidates=[c.model_dump() for c in result.candidates],
    )
    _log_usage(store, tenant.tenant_id, result)
    updated_conv = store.get_conversation(tenant.tenant_id, conversation_id) or conv

    return SendMessageResponse(
        conversation=updated_conv,
        user_message=user_messages[-1],
        assistant_message=assistant_msg,
        decision=result.decision,
        usage=result.usage,
        candidates=result.candidates,
    )


@router.post("/v1/conversations", response_model=ConversationRecord, tags=["workspace"])
async def create_conversation(
    payload: CreateConversationRequest,
    request: Request,
    tenant: TenantContext = Depends(require_tenant),  # noqa: B008
) -> ConversationRecord:
    """Create a new persistent conversation (optionally inside a project)."""
    store = _get_store(request)
    if payload.project_id is not None:
        if store.get_project(tenant.tenant_id, payload.project_id) is None:
            raise HTTPException(status_code=404, detail="Project not found.")
    return store.create_conversation(
        tenant_id=tenant.tenant_id,
        title=payload.title.strip() or "New Chat",
        project_id=payload.project_id,
    )


@router.get(
    "/v1/conversations/{conversation_id}",
    response_model=ConversationDetailResponse,
    tags=["workspace"],
)
async def get_conversation(
    conversation_id: str,
    request: Request,
    tenant: TenantContext = Depends(require_tenant),  # noqa: B008
) -> ConversationDetailResponse:
    """Retrieve a conversation along with its full message history."""
    store = _get_store(request)
    conv = store.get_conversation(tenant.tenant_id, conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    messages = store.get_chat_messages(tenant.tenant_id, conversation_id)
    return ConversationDetailResponse(conversation=conv, messages=messages)


@router.delete("/v1/conversations/{conversation_id}", tags=["workspace"])
async def delete_conversation(
    conversation_id: str,
    request: Request,
    tenant: TenantContext = Depends(require_tenant),  # noqa: B008
) -> dict[str, bool | str]:
    """Delete a conversation and all of its persisted messages."""
    deleted = _get_store(request).delete_conversation(tenant.tenant_id, conversation_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {"conversation_id": conversation_id, "deleted": True}


@router.post(
    "/v1/conversations/{conversation_id}/messages",
    response_model=SendMessageResponse,
    tags=["workspace"],
)
async def send_conversation_message(
    conversation_id: str,
    payload: SendMessageRequest,
    request: Request,
    tenant: TenantContext = Depends(require_tenant),  # noqa: B008
) -> SendMessageResponse:
    """Persist user message, run zero-choice AIKernel orchestration, and save AI reply."""
    _validate_attachments(payload.attachments)
    store = _get_store(request)
    conv = store.get_conversation(tenant.tenant_id, conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    kernel_messages: list[Message] = []
    if conv.project_id:
        project = store.get_project(tenant.tenant_id, conv.project_id)
        if project and project.system_prompt:
            kernel_messages.append(Message(role=Role.SYSTEM, content=project.system_prompt))

    history = store.get_chat_messages(tenant.tenant_id, conversation_id)
    for item in history[-20:]:
        hist_atts = [Attachment.model_validate(a) for a in item.attachments[:4]]
        kernel_messages.append(
            Message(role=Role(item.role), content=item.content, attachments=hist_atts)
        )
    kernel_messages.append(
        Message(role=Role.USER, content=payload.content, attachments=payload.attachments)
    )

    kernel_req = KernelRequest(
        messages=kernel_messages,
        strategy=payload.strategy,
        tenant_id=tenant.tenant_id,
        temperature=payload.temperature,
        max_tokens=payload.max_tokens,
    )
    try:
        result = await _get_kernel(request).execute(kernel_req)
    except (ProviderError, RuntimeError) as exc:
        logger.warning(
            "Conversation execution failed [request_id=%s]: %s", kernel_req.request_id, exc
        )
        raise HTTPException(
            status_code=503,
            detail="Upstream AI providers are temporarily unavailable.",
        ) from exc

    user_msg = store.add_chat_message(
        tenant_id=tenant.tenant_id,
        conversation_id=conversation_id,
        role="user",
        content=_format_stored_user_content(payload.content, payload.attachments),
        attachments=[a.model_dump() for a in payload.attachments],
    )
    assistant_msg = store.add_chat_message(
        tenant_id=tenant.tenant_id,
        conversation_id=conversation_id,
        role="assistant",
        content=result.content,
        models=",".join(result.contributing_models),
        task_category=result.decision.task_category.value,
        execution_mode=result.decision.execution_mode,
        cost_usd=result.usage.estimated_cost_usd,
        latency_ms=result.usage.latency_ms,
        candidates=[c.model_dump() for c in result.candidates],
    )
    _log_usage(store, tenant.tenant_id, result)
    updated_conv = store.get_conversation(tenant.tenant_id, conversation_id) or conv

    return SendMessageResponse(
        conversation=updated_conv,
        user_message=user_msg,
        assistant_message=assistant_msg,
        decision=result.decision,
        usage=result.usage,
        candidates=result.candidates,
    )


@router.post("/v1/conversations/{conversation_id}/messages/stream", tags=["workspace"])
async def stream_conversation_message(
    conversation_id: str,
    payload: SendMessageRequest,
    request: Request,
    tenant: TenantContext = Depends(require_tenant),  # noqa: B008
) -> StreamingResponse:
    """Stream live routing stages, text chunks, and final persisted response over SSE."""
    _validate_attachments(payload.attachments)
    store = _get_store(request)
    conv = store.get_conversation(tenant.tenant_id, conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    kernel = _get_kernel(request)
    kernel_messages: list[Message] = []
    if conv.project_id:
        project = store.get_project(tenant.tenant_id, conv.project_id)
        if project and project.system_prompt:
            kernel_messages.append(Message(role=Role.SYSTEM, content=project.system_prompt))

    history = store.get_chat_messages(tenant.tenant_id, conversation_id)
    for item in history[-20:]:
        hist_atts = [Attachment.model_validate(a) for a in item.attachments[:4]]
        kernel_messages.append(
            Message(role=Role(item.role), content=item.content, attachments=hist_atts)
        )
    kernel_messages.append(
        Message(role=Role.USER, content=payload.content, attachments=payload.attachments)
    )

    kernel_req = KernelRequest(
        messages=kernel_messages,
        strategy=payload.strategy,
        tenant_id=tenant.tenant_id,
        temperature=payload.temperature,
        max_tokens=payload.max_tokens,
    )

    def _sse(event: str, data: dict[str, object]) -> str:
        return f"event: {event}\ndata: {json.dumps(data)}\n\n"

    async def _event_stream() -> AsyncIterator[str]:
        try:
            preview = kernel.router.route(
                kernel_req,
                available_providers=set(kernel.providers.keys()),
            )
            yield _sse(
                "status",
                {
                    "stage": "executing",
                    "task_category": preview.task_category.value,
                    "execution_mode": preview.execution_mode,
                    "selected_models": preview.selected_models,
                },
            )
        except RuntimeError as exc:
            logger.warning("Pre-route failed [request_id=%s]: %s", kernel_req.request_id, exc)
            yield _sse("error", {"detail": "Upstream AI providers are temporarily unavailable."})
            return

        result: KernelResponse | None = None
        try:
            async for item in kernel.execute_stream(kernel_req):
                if isinstance(item, str):
                    yield _sse("chunk", {"delta": item})
                else:
                    result = item
        except (ProviderError, RuntimeError) as exc:
            logger.warning(
                "Stream execution failed [request_id=%s]: %s", kernel_req.request_id, exc
            )
            yield _sse("error", {"detail": "Upstream AI providers are temporarily unavailable."})
            return

        if result is None:
            yield _sse("error", {"detail": "Upstream AI providers returned an empty response."})
            return

        user_msg = store.add_chat_message(
            tenant_id=tenant.tenant_id,
            conversation_id=conversation_id,
            role="user",
            content=_format_stored_user_content(payload.content, payload.attachments),
            attachments=[a.model_dump() for a in payload.attachments],
        )
        assistant_msg = store.add_chat_message(
            tenant_id=tenant.tenant_id,
            conversation_id=conversation_id,
            role="assistant",
            content=result.content,
            models=",".join(result.contributing_models),
            task_category=result.decision.task_category.value,
            execution_mode=result.decision.execution_mode,
            cost_usd=result.usage.estimated_cost_usd,
            latency_ms=result.usage.latency_ms,
            candidates=[c.model_dump() for c in result.candidates],
        )
        _log_usage(store, tenant.tenant_id, result)
        updated_conv = store.get_conversation(tenant.tenant_id, conversation_id) or conv

        final_payload = SendMessageResponse(
            conversation=updated_conv,
            user_message=user_msg,
            assistant_message=assistant_msg,
            decision=result.decision,
            usage=result.usage,
            candidates=result.candidates,
        )
        yield _sse("done", final_payload.model_dump())

    return StreamingResponse(
        _event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache"},
    )
