"""FastAPI route definitions wrapping AIKernel."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from api.schemas import (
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
)
from kernel.orchestrator import AIKernel
from kernel.providers import ProviderError
from kernel.types import KernelRequest, Message, Role, RoutingStrategy

router = APIRouter()

_VIRTUAL_MODEL_TO_STRATEGY: dict[str, RoutingStrategy] = {
    "auto": RoutingStrategy.AUTO,
    "auto:auto": RoutingStrategy.AUTO,
    "auto:quality": RoutingStrategy.QUALITY,
    "auto:fast": RoutingStrategy.FAST,
    "auto:economy": RoutingStrategy.ECONOMY,
    "auto:synthesize": RoutingStrategy.SYNTHESIZE,
}


def _get_kernel(request: Request) -> AIKernel:
    """Retrieve the shared AIKernel instance attached to app.state."""
    return request.app.state.kernel  # type: ignore[no-any-return]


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
async def orchestrate(payload: OrchestrateRequest, request: Request) -> OrchestrateResponse:
    kernel = _get_kernel(request)
    kernel_req = KernelRequest(
        messages=payload.messages,
        strategy=payload.strategy,
        tenant_id=payload.tenant_id,
        user_id=payload.user_id,
        temperature=payload.temperature,
        max_tokens=payload.max_tokens,
    )
    try:
        result = await kernel.execute(kernel_req)

    except (ProviderError, RuntimeError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return OrchestrateResponse(
        request_id=result.request_id,
        content=result.content,
        decision=result.decision,
        usage=result.usage,
        contributing_models=result.contributing_models,
    )


@router.post("/v1/chat/completions", response_model=OpenAIChatResponse, tags=["openai-compatible"])
async def chat_completions(payload: OpenAIChatRequest, request: Request) -> OpenAIChatResponse:

    kernel = _get_kernel(request)
    strategy = _VIRTUAL_MODEL_TO_STRATEGY.get(payload.model.lower(), RoutingStrategy.AUTO)
    messages = [Message(role=Role(m.role), content=m.content) for m in payload.messages]
    kernel_req = KernelRequest(
        messages=messages,
        strategy=strategy,
        user_id=payload.user,
        temperature=payload.temperature,
        max_tokens=payload.max_tokens,
    )
    try:
        result = await kernel.execute(kernel_req)
    except (ProviderError, RuntimeError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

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
