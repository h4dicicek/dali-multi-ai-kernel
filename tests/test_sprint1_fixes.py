"""Tests verifying Sprint 1 bug fixes (B1-B6) and security hardening (S1-S2)."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest

from api.app import create_app
from api.streaming import stream_kernel_response
from kernel.orchestrator import AIKernel, ResponseSynthesizer
from kernel.providers import BaseProvider, MockProvider, ProviderError, ProviderResult
from kernel.registry import CircuitBreaker, CircuitState, ModelProfile, ModelRegistry
from kernel.router import SmartRouter
from kernel.types import (
    Attachment,
    KernelRequest,
    KernelResponse,
    Message,
    Role,
    RoutingDecision,
    RoutingStrategy,
    TaskCategory,
    UsageMetrics,
)
from saas import SaaSStore


class _Always400Provider(BaseProvider):
    @property
    def name(self) -> str:
        return "client_err"

    async def generate(self, request: KernelRequest, model: str) -> ProviderResult:
        raise ProviderError(self.name, "HTTP 400: unsupported content", retryable=False)


@pytest.mark.asyncio
async def test_b1_sse_stream_emits_finish_reason_stop_only_once() -> None:
    response = KernelResponse(
        request_id="req1",
        content="A" * 100,
        decision=RoutingDecision(
            task_category=TaskCategory.GENERAL,
            strategy=RoutingStrategy.AUTO,
            selected_models=["openai/gpt-6.2-sol"],
            reason="test",
        ),
        usage=UsageMetrics(),
        contributing_models=["openai/gpt-6.2-sol"],
    )
    frames = [frame async for frame in stream_kernel_response(response, chunk_size=25)]
    data_frames = [
        json.loads(f[len("data: ") :].strip())
        for f in frames
        if f.startswith("data: ") and "[DONE]" not in f
    ]
    stop_frames = [f for f in data_frames if f["choices"][0]["finish_reason"] == "stop"]
    assert len(stop_frames) == 1
    assert data_frames[-1]["choices"][0]["finish_reason"] == "stop"


@pytest.mark.asyncio
async def test_b2_circuit_breaker_ignores_non_retryable_4xx_errors() -> None:
    breaker = CircuitBreaker(failure_threshold=1, recovery_timeout_seconds=30.0)
    registry = ModelRegistry(
        models=[
            ModelProfile(
                model_id="client_err/m1",
                provider="client_err",
                model_name="m1",
                capabilities={TaskCategory.GENERAL: 0.99},
            ),
            ModelProfile(
                model_id="backup/m2",
                provider="backup",
                model_name="m2",
                capabilities={TaskCategory.GENERAL: 0.5},
            ),
        ]
    )
    kernel = AIKernel(
        providers={
            "client_err": _Always400Provider(),
            "backup": MockProvider(name="backup", latency_ms=1.0),
        },
        registry=registry,
        circuit_breaker=breaker,
    )
    req = KernelRequest(messages=[Message(role=Role.USER, content="Hello")])
    res = await kernel.execute(req)
    assert res.contributing_models == ["backup/m2"]
    assert breaker.state("client_err") == CircuitState.CLOSED


def test_b3_router_prefers_vision_and_pdf_capable_models() -> None:
    registry = ModelRegistry(
        models=[
            ModelProfile(
                model_id="groq/llama-text",
                provider="groq",
                model_name="llama-text",
                capabilities={TaskCategory.GENERAL: 0.99},
                speed_score=0.99,
                supports_vision=False,
                supports_pdf=False,
            ),
            ModelProfile(
                model_id="gemini/gemini-vision",
                provider="gemini",
                model_name="gemini-vision",
                capabilities={TaskCategory.GENERAL: 0.85},
                speed_score=0.80,
                supports_vision=True,
                supports_pdf=True,
            ),
        ]
    )
    router = SmartRouter(registry=registry)

    img_req = KernelRequest(
        messages=[
            Message(
                role=Role.USER,
                content="What is in this image?",
                attachments=[
                    Attachment(
                        name="img.png",
                        mime_type="image/png",
                        kind="image",
                        data_base64="iVBORw0KGgo=",
                    )
                ],
            )
        ]
    )
    decision = router.route(img_req, available_providers={"groq", "gemini"})
    assert decision.selected_models == ["gemini/gemini-vision"]


def test_b4_synthesizer_and_critic_preserve_history_system_and_attachments() -> None:
    synth = ResponseSynthesizer()
    att = Attachment(
        name="diagram.png",
        mime_type="image/png",
        kind="image",
        data_base64="iVBORw0KGgo=",
    )
    orig = KernelRequest(
        messages=[
            Message(role=Role.SYSTEM, content="Always reply in Turkish."),
            Message(role=Role.USER, content="We are designing a payment service."),
            Message(role=Role.ASSISTANT, content="Got it, tell me the constraints."),
            Message(role=Role.USER, content="Review this diagram", attachments=[att]),
        ]
    )
    draft = ProviderResult(provider="openai", model="m1", content="Draft answer")

    critic_req = synth.build_critic_request(orig, draft)
    assert "Always reply in Turkish." in critic_req.last_user_message
    assert "payment service" in critic_req.last_user_message
    assert len(critic_req.messages[-1].attachments) == 1
    assert critic_req.messages[-1].attachments[0].name == "diagram.png"

    synth_req = synth.build_synthesis_request(orig, [draft])
    assert "Always reply in Turkish." in synth_req.last_user_message
    assert len(synth_req.messages[-1].attachments) == 1


@pytest.mark.asyncio
async def test_b5_b6_s1_s2_persistence_openai_multimodal_body_limit_and_sri(
    tmp_path: Path,
) -> None:
    store = SaaSStore(db_path=tmp_path / "sprint1.db")
    app = create_app(
        kernel=AIKernel(providers={"openai": MockProvider(name="openai", latency_ms=1.0)}),
        store=store,
        auth_enabled=False,
    )
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        # B5: Attachments persist in SQLite and reload on GET conversation
        conv_id = (await client.post("/v1/conversations", json={"title": "Persist"})).json()[
            "conversation_id"
        ]
        send_res = await client.post(
            f"/v1/conversations/{conv_id}/messages",
            json={
                "content": "Inspect image",
                "attachments": [
                    {
                        "name": "shot.png",
                        "mime_type": "image/png",
                        "kind": "image",
                        "data_base64": "iVBORw0KGgo=",
                    }
                ],
            },
        )
        assert send_res.status_code == 200
        detail = (await client.get(f"/v1/conversations/{conv_id}")).json()
        assert len(detail["messages"][0]["attachments"]) == 1
        assert detail["messages"][0]["attachments"][0]["name"] == "shot.png"

        # B6: /v1/chat/completions accepts OpenAI multimodal array content
        mm_res = await client.post(
            "/v1/chat/completions",
            json={
                "model": "auto",
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "Describe this"},
                            {
                                "type": "image_url",
                                "image_url": {"url": "data:image/png;base64,iVBORw0KGgo="},
                            },
                        ],
                    }
                ],
            },
        )
        assert mm_res.status_code == 200

        # S1: Reject oversized Content-Length with HTTP 413
        big_res = await client.post(
            "/v1/orchestrate",
            content=b"{}",
            headers={"Content-Type": "application/json", "Content-Length": str(30 * 1024 * 1024)},
        )
        assert big_res.status_code == 413

        # S2: KaTeX CDN tags include SRI integrity hashes
        html = (await client.get("/")).text
        assert (
            'integrity="sha384-nB0miv6/jRmo5UMMR1wu3Gz6NLsoTkbqJghGIsx//Rlm+ZU03BU6SQNC66uf4l5+"'
            in html
        )
        assert (
            'integrity="sha384-7zkQWkzuo3B5mTepMUcHkMB5jZaolc2xDwL6VFqjFALcbeS9Ggm/Yr2r3Dy4lfFg"'
            in html
        )

    store.close()
