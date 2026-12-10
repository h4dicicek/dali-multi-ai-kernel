"""FastAPI route definitions wrapping AIKernel and SaaS metering/auth."""

from __future__ import annotations

import logging
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse, StreamingResponse

from api.dependencies import TenantContext, require_admin, require_tenant
from api.schemas import (
    CreateAPIKeyRequest,
    CreateAPIKeyResponse,
    HealthResponse,
    ModelInfo,
    ModelsListResponse,
    OpenAIChatChoice,
    OpenAIChatMessage,
    OpenAIChatRequest,
    OpenAIChatResponse,
    OpenAIUsage,
    OrchestrateRequest,
    OrchestrateResponse,
    RevokeAPIKeyResponse,
)
from api.streaming import stream_kernel_response
from kernel.orchestrator import AIKernel
from kernel.providers import ProviderError
from kernel.types import KernelRequest, KernelResponse, Message, Role, RoutingStrategy
from saas import SaaSStore, TenantKeyRecord, UsageRecord, UsageSummary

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
    return HealthResponse(status="ok", providers=provider_states)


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
    strategy = _VIRTUAL_MODEL_TO_STRATEGY.get(payload.model.lower(), RoutingStrategy.AUTO)
    messages = [Message(role=Role(m.role), content=m.content) for m in payload.messages]
    kernel_req = KernelRequest(
        messages=messages,
        strategy=strategy,
        tenant_id=tenant.tenant_id,
        user_id=payload.user,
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

    _log_usage(_get_store(request), tenant.tenant_id, result)

    if payload.stream:
        return StreamingResponse(
            stream_kernel_response(result),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache"},
        )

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
