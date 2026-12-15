"""Regression tests for post-v1.1 audit fixes (pinning, project edit, rate-limiter, body guard)."""

from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path

import httpx
import pytest

from api.app import create_app
from kernel.cache import TTLResponseCache
from kernel.orchestrator import AIKernel
from kernel.providers import MockProvider
from kernel.registry import ModelProfile, ModelRegistry
from kernel.router import SmartRouter
from kernel.types import KernelRequest, Message, Role, TaskCategory
from saas import SaaSStore, SlidingWindowRateLimiter


def test_router_pins_preferred_model_with_fallback_order() -> None:
    registry = ModelRegistry(
        models=[
            ModelProfile(
                model_id="openai/gpt-6.2-sol",
                provider="openai",
                model_name="gpt-6.2-sol",
                capabilities={TaskCategory.GENERAL: 0.98},
                speed_score=0.90,
            ),
            ModelProfile(
                model_id="gemini/gemini-4-hydrogen",
                provider="gemini",
                model_name="gemini-4-hydrogen",
                capabilities={TaskCategory.GENERAL: 0.85},
                speed_score=0.80,
            ),
        ]
    )
    router = SmartRouter(registry=registry)

    req_pinned = KernelRequest(
        messages=[Message(role=Role.USER, content="Hello there")],
        preferred_model="gemini-4-hydrogen",
    )
    decision = router.route(req_pinned, available_providers={"openai", "gemini"})
    assert decision.selected_models == ["gemini/gemini-4-hydrogen"]
    assert decision.execution_mode == "single"
    assert list(decision.scores.keys())[0] == "gemini/gemini-4-hydrogen"

    req_auto = KernelRequest(messages=[Message(role=Role.USER, content="Hello there")])
    assert TTLResponseCache.make_key(req_pinned) != TTLResponseCache.make_key(req_auto)


def test_store_update_project_enforces_tenant_isolation(tmp_path: Path) -> None:
    store = SaaSStore(db_path=tmp_path / "proj_edit.db")
    proj = store.create_project(
        tenant_id="t1",
        name="Initial",
        description="Old desc",
        system_prompt="Old prompt",
    )

    assert (
        store.update_project(
            "t2",
            proj.project_id,
            name="Hacked",
            description="x",
            system_prompt="y",
        )
        is None
    )

    updated = store.update_project(
        "t1",
        proj.project_id,
        name="Updated Name",
        description="New desc",
        system_prompt="Reply strictly in JSON.",
    )
    assert updated is not None
    assert updated.name == "Updated Name"
    assert updated.description == "New desc"
    assert updated.system_prompt == "Reply strictly in JSON."
    store.close()


def test_rate_limiter_prunes_expired_keys_and_stays_bounded() -> None:
    limiter = SlidingWindowRateLimiter(window_seconds=0.0, max_tracked_keys=4)
    for idx in range(20):
        allowed, _ = limiter.check_and_record(f"ip-{idx}", limit=5)
        assert allowed is True
        assert len(limiter._requests) <= 4


def test_ui_and_app_version_include_audit_fixes(tmp_path: Path) -> None:
    store = SaaSStore(db_path=tmp_path / "ver.db")
    app = create_app(
        kernel=AIKernel(providers={"openai": MockProvider(name="openai", latency_ms=1.0)}),
        store=store,
        auth_enabled=False,
    )
    assert app.version == "1.2.0"

    static_dir = Path(__file__).resolve().parents[1] / "src" / "api" / "static"
    app_js = (static_dir / "app.js").read_text(encoding="utf-8")
    assert "function openEditProjectModal(" in app_js
    assert 'sessionStorage.getItem("ai_kernel_bearer")' in app_js
    assert "function checkAuthPrompt(" in app_js
    store.close()


@pytest.mark.asyncio
async def test_async_openai_live_stream_project_patch_and_chunked_413(tmp_path: Path) -> None:
    store = SaaSStore(db_path=tmp_path / "async_audit.db")
    app = create_app(
        kernel=AIKernel(
            providers={
                "openai": MockProvider(name="openai", latency_ms=1.0),
                "gemini": MockProvider(name="gemini", latency_ms=1.0),
            }
        ),
        store=store,
        auth_enabled=False,
    )
    # Use a tiny 128-byte body limit instance to verify chunked stream rejection cleanly
    from api.middleware import BodySizeLimitMiddleware

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. PATCH /v1/projects/{id}
        created = (
            await client.post("/v1/projects", json={"name": "P1", "system_prompt": "Old"})
        ).json()
        patched = await client.patch(
            f"/v1/projects/{created['project_id']}",
            json={"name": "P1-Edited", "description": "D", "system_prompt": "New"},
        )
        assert patched.status_code == 200
        assert patched.json()["name"] == "P1-Edited"

        # 2. /v1/chat/completions live streaming with explicit model pinning
        stream_res = await client.post(
            "/v1/chat/completions",
            json={
                "model": "gemini/gemini-4-hydrogen",
                "stream": True,
                "messages": [{"role": "user", "content": "Ping"}],
            },
        )
        assert stream_res.status_code == 200
        assert "gemini/gemini-4-hydrogen" in stream_res.text
        assert "data: [DONE]" in stream_res.text

    # 3. Verify chunked stream without Content-Length is rejected when exceeding max_bytes
    tiny_guarded = BodySizeLimitMiddleware(app, max_bytes=64)

    async def _chunked_body() -> AsyncIterator[bytes]:
        yield b'{"messages":[{"role":"user","content":"'
        yield b"X" * 128
        yield b'"}]}'

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=tiny_guarded),
        base_url="http://test",
    ) as guarded_client:
        res_413 = await guarded_client.post(
            "/v1/orchestrate",
            content=_chunked_body(),
            headers={"Content-Type": "application/json"},
        )
        assert res_413.status_code == 413
        assert res_413.headers.get("X-Content-Type-Options") == "nosniff"

    store.close()
