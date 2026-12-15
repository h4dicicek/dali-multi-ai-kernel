"""Tests for v1.2 features (A1-A6): candidates, Ollama discovery, adaptive EMA, pin/edit, CSP."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest
from fastapi import Response

from api.middleware import apply_security_headers
from kernel.discovery import discover_ollama_models, infer_ollama_profile, ollama_root_url
from kernel.orchestrator import AIKernel
from kernel.providers import MockProvider
from kernel.registry import LatencyTracker, ModelProfile, ModelRegistry
from kernel.router import SmartRouter
from kernel.types import KernelRequest, Message, Role, RoutingStrategy, TaskCategory
from saas import SaaSStore


def test_a1_store_persists_and_reloads_candidate_drafts(tmp_path: Path) -> None:
    store = SaaSStore(db_path=tmp_path / "cands.db")
    conv = store.create_conversation(tenant_id="t1", title="Multi")
    store.add_chat_message(
        tenant_id="t1",
        conversation_id=conv.conversation_id,
        role="assistant",
        content="Final merged answer",
        execution_mode="critic",
        candidates=[
            {
                "model": "openai/m1",
                "role_label": "producer_draft",
                "content": "Draft 1",
                "latency_ms": 120.0,
            },
            {
                "model": "gemini/m2",
                "role_label": "critic_refined",
                "content": "Refined",
                "latency_ms": 95.0,
            },
        ],
    )
    loaded = store.get_chat_messages("t1", conv.conversation_id)
    assert len(loaded) == 1
    assert len(loaded[0].candidates) == 2
    assert loaded[0].candidates[0]["role_label"] == "producer_draft"
    assert loaded[0].candidates[1]["model"] == "gemini/m2"
    store.close()


@pytest.mark.asyncio
async def test_a1_kernel_populates_candidates_in_synthesis_and_critic() -> None:
    kernel = AIKernel(
        providers={
            "openai": MockProvider(name="openai", latency_ms=1.0),
            "anthropic": MockProvider(name="anthropic", latency_ms=1.0),
            "gemini": MockProvider(name="gemini", latency_ms=1.0),
        }
    )
    synth_res = await kernel.execute(
        KernelRequest(
            messages=[Message(role=Role.USER, content="Compare architectures")],
            strategy=RoutingStrategy.SYNTHESIZE,
        )
    )
    assert len(synth_res.candidates) >= 2
    assert all(c.role_label == "candidate" for c in synth_res.candidates)

    critic_res = await kernel.execute(
        KernelRequest(
            messages=[Message(role=Role.USER, content="Write an async queue")],
            strategy=RoutingStrategy.CRITIC,
        )
    )
    assert len(critic_res.candidates) == 2
    assert critic_res.candidates[0].role_label == "producer_draft"
    assert critic_res.candidates[1].role_label == "critic_refined"


def test_a3_ollama_url_normalization_and_profile_inference() -> None:
    assert ollama_root_url("http://localhost:11434/v1/") == "http://localhost:11434"
    assert ollama_root_url("http://127.0.0.1:11434") == "http://127.0.0.1:11434"

    vision_prof = infer_ollama_profile("llava:7b")
    assert vision_prof.supports_vision is True
    assert vision_prof.cost_per_1k_input == 0.0

    coder_prof = infer_ollama_profile("qwen2.5-coder:14b")
    assert coder_prof.capabilities[TaskCategory.CODING] >= 0.87

    reason_prof = infer_ollama_profile("deepseek-r1:14b")
    assert reason_prof.capabilities[TaskCategory.REASONING] >= 0.88


@pytest.mark.asyncio
async def test_a3_discover_ollama_models_registers_new_tags() -> None:
    def _handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/tags"
        return httpx.Response(
            200,
            json={"models": [{"name": "mistral:7b"}, {"name": "gemma3:12b"}]},
        )

    registry = ModelRegistry()
    async with httpx.AsyncClient(transport=httpx.MockTransport(_handler)) as mock_http:
        added = await discover_ollama_models(
            "http://ollama.local:11434/v1",
            registry,
            client=mock_http,
        )
    assert added == ["ollama/mistral:7b", "ollama/gemma3:12b"]
    gemma = registry.get("ollama/gemma3:12b")
    assert gemma is not None
    assert gemma.supports_vision is True


def test_a4_adaptive_latency_tracker_shifts_router_ranking() -> None:
    tracker = LatencyTracker(alpha=0.5, reference_ms=2000.0)
    registry = ModelRegistry(
        models=[
            ModelProfile(
                model_id="prov_a/slow_live",
                provider="prov_a",
                model_name="slow_live",
                capabilities={TaskCategory.FAST_QA: 0.90},
                speed_score=0.92,
            ),
            ModelProfile(
                model_id="prov_b/fast_live",
                provider="prov_b",
                model_name="fast_live",
                capabilities={TaskCategory.FAST_QA: 0.90},
                speed_score=0.88,
            ),
        ]
    )
    router = SmartRouter(registry=registry, latency_tracker=tracker)
    req = KernelRequest(
        messages=[Message(role=Role.USER, content="Quick ping")],
        strategy=RoutingStrategy.FAST,
    )

    # Cold start: prov_a wins due to slightly higher static speed_score
    assert router.route(req).selected_models == ["prov_a/slow_live"]

    # Live telemetry: prov_a stalls at 18s while prov_b responds in 250ms
    tracker.record("prov_a/slow_live", 18_000.0)
    tracker.record("prov_b/fast_live", 250.0)
    assert router.route(req).selected_models == ["prov_b/fast_live"]


def test_a5_pin_conversations_and_delete_last_turn(tmp_path: Path) -> None:
    store = SaaSStore(db_path=tmp_path / "pin_edit.db")
    older = store.create_conversation(tenant_id="t1", title="Older Important")
    newer = store.create_conversation(tenant_id="t1", title="Newer Casual")
    store.add_chat_message(
        tenant_id="t1", conversation_id=newer.conversation_id, role="user", content="Bump newer"
    )
    store.add_chat_message(
        tenant_id="t1",
        conversation_id=newer.conversation_id,
        role="assistant",
        content="Reply to newer",
    )

    # Before pinning: newer is first
    assert store.list_conversations("t1")[0].conversation_id == newer.conversation_id

    # Pin older: older floats to top of both list and search
    pinned = store.update_conversation("t1", older.conversation_id, is_pinned=True)
    assert pinned is not None and pinned.is_pinned is True
    assert store.list_conversations("t1")[0].conversation_id == older.conversation_id

    # Delete last turn removes user+assistant pair cleanly
    assert len(store.get_chat_messages("t1", newer.conversation_id)) == 2
    assert store.delete_last_turn("t1", newer.conversation_id) is True
    assert store.get_chat_messages("t1", newer.conversation_id) == []
    store.close()


def test_a6_modular_static_bundle_and_strict_csp_headers() -> None:
    static_dir = Path(__file__).resolve().parents[1] / "src" / "api" / "static"
    html = (static_dir / "index.html").read_text(encoding="utf-8")
    css = (static_dir / "styles.css").read_text(encoding="utf-8")
    app_js = (static_dir / "app.js").read_text(encoding="utf-8")
    preview_html = (static_dir / "preview.html").read_text(encoding="utf-8")

    # Main index.html has zero inline <style> or inline <script> blocks
    assert "<style>" not in html
    assert "<script>" not in html
    assert 'href="/static/styles.css"' in html
    assert 'src="/static/app.js"' in html
    assert 'id="systemModal"' in html
    assert 'id="exportChatBtn"' in html
    assert ".sp-cand-item" in css
    assert "function loadSystemModal(" in app_js
    assert "function togglePinConversation(" in app_js
    assert "function editLastUserMessage(" in app_js
    assert 'mode === "mermaid"' in preview_html

    # Main app CSP forbids 'unsafe-inline' in script-src
    main_resp = apply_security_headers(Response(), "req-main", path="/")
    main_csp = main_resp.headers["Content-Security-Policy"]
    assert "script-src 'self' https://cdn.jsdelivr.net;" in main_csp
    assert "X-Frame-Options" in main_resp.headers
    assert main_resp.headers["X-Frame-Options"] == "DENY"

    # Sandboxed preview frame gets isolated connect-src 'none' and SAMEORIGIN framing
    prev_resp = apply_security_headers(Response(), "req-prev", path="/static/preview.html")
    prev_csp = prev_resp.headers["Content-Security-Policy"]
    assert "connect-src 'none'" in prev_csp
    assert prev_resp.headers["X-Frame-Options"] == "SAMEORIGIN"
