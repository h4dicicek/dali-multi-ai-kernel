"""Tests for Sprint 3: conversation rename, search, regenerate, and keyboard shortcuts."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest

from api.app import create_app
from kernel.orchestrator import AIKernel
from kernel.providers import MockProvider
from saas import SaaSStore


def test_store_rename_search_and_delete_last_assistant(tmp_path: Path) -> None:
    store = SaaSStore(db_path=tmp_path / "sprint3.db")
    c1 = store.create_conversation(tenant_id="t1", title="Original Title")
    c2 = store.create_conversation(tenant_id="t1", title="Other Chat")
    store.add_chat_message(
        tenant_id="t1", conversation_id=c1.conversation_id, role="user", content="Explain FastAPI"
    )
    store.add_chat_message(
        tenant_id="t1",
        conversation_id=c1.conversation_id,
        role="assistant",
        content="FastAPI is an async web framework.",
    )
    store.add_chat_message(
        tenant_id="t1", conversation_id=c2.conversation_id, role="user", content="Docker tips"
    )

    renamed = store.rename_conversation("t1", c1.conversation_id, "FastAPI Guide")
    assert renamed is not None
    assert renamed.title == "FastAPI Guide"

    by_title = store.search_conversations("t1", "Guide")
    assert [c.conversation_id for c in by_title] == [c1.conversation_id]

    by_body = store.search_conversations("t1", "Docker")
    assert [c.conversation_id for c in by_body] == [c2.conversation_id]

    assert store.delete_last_assistant_message("t1", c1.conversation_id) is True
    assert len(store.get_chat_messages("t1", c1.conversation_id)) == 1
    assert store.delete_last_assistant_message("t1", c1.conversation_id) is False
    store.close()


@pytest.mark.asyncio
async def test_api_rename_search_and_regenerate_endpoints(tmp_path: Path) -> None:
    store = SaaSStore(db_path=tmp_path / "sprint3_api.db")
    app = create_app(
        kernel=AIKernel(providers={"openai": MockProvider(name="openai", latency_ms=1.0)}),
        store=store,
        auth_enabled=False,
    )
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        conv = (await client.post("/v1/conversations", json={"title": "Init"})).json()
        cid = conv["conversation_id"]
        await client.post(f"/v1/conversations/{cid}/messages", json={"content": "Redis caching"})

        ren = await client.patch(f"/v1/conversations/{cid}", json={"title": "Redis Notes"})
        assert ren.status_code == 200
        assert ren.json()["title"] == "Redis Notes"

        found = await client.get("/v1/conversations?q=Redis")
        assert found.status_code == 200
        assert len(found.json()) == 1

        regen = await client.post(f"/v1/conversations/{cid}/regenerate", json={"strategy": "auto"})
        assert regen.status_code == 200
        assert "Redis caching" in regen.json()["assistant_message"]["content"]

    store.close()


def test_ui_includes_search_rename_regenerate_and_shortcuts() -> None:
    static_dir = Path(__file__).resolve().parents[1] / "src" / "api" / "static"
    html = (static_dir / "index.html").read_text(encoding="utf-8")
    app_js = (static_dir / "app.js").read_text(encoding="utf-8")
    assert 'id="convSearchInput"' in html
    assert "function renameConversation(" in app_js
    assert "function regenerateLastReply(" in app_js
    assert 'e.key.toLowerCase() === "k"' in app_js
    assert 'e.key === "Escape"' in app_js
