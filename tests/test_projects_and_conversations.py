"""Tests for persistent Projects, Conversations, and multi-tenant workspace isolation."""

from fastapi.testclient import TestClient

from api.app import create_app
from kernel.orchestrator import AIKernel
from kernel.providers import MockProvider
from saas import SaaSStore


def _make_workspace_client(*, auth_enabled: bool = False) -> tuple[TestClient, SaaSStore]:
    store = SaaSStore(db_path=":memory:")
    providers = {
        "openai": MockProvider(name="openai", latency_ms=1.0),
        "anthropic": MockProvider(name="anthropic", latency_ms=1.0),
        "gemini": MockProvider(name="gemini", latency_ms=1.0),
        "deepseek": MockProvider(name="deepseek", latency_ms=1.0),
    }
    app = create_app(
        kernel=AIKernel(providers=providers),
        store=store,
        auth_enabled=auth_enabled,
        admin_api_key="admin-secret",
    )
    return TestClient(app), store


def test_projects_and_persistent_conversations_lifecycle() -> None:
    client, _ = _make_workspace_client(auth_enabled=False)

    # 1. Create a project with custom instructions
    proj_resp = client.post(
        "/v1/projects",
        json={
            "name": "SaaS Backend",
            "description": "Core API engineering",
            "system_prompt": "Always answer concisely with Python examples.",
        },
    )
    assert proj_resp.status_code == 200
    project_id = proj_resp.json()["project_id"]

    # 2. Create a conversation inside that project
    conv_resp = client.post(
        "/v1/conversations",
        json={"title": "New Chat", "project_id": project_id},
    )
    assert conv_resp.status_code == 200
    conv_id = conv_resp.json()["conversation_id"]

    # 3. Send a message (zero-choice AUTO default) -> auto-titles conversation & persists both turns
    msg_resp = client.post(
        f"/v1/conversations/{conv_id}/messages",
        json={"content": "What is DNS?"},
    )
    assert msg_resp.status_code == 200
    body = msg_resp.json()
    assert body["conversation"]["title"] == "What is DNS?"
    assert body["user_message"]["role"] == "user"
    assert body["assistant_message"]["role"] == "assistant"
    assert body["decision"]["execution_mode"] == "single"

    # 4. Reload conversation -> both messages persisted
    detail = client.get(f"/v1/conversations/{conv_id}")
    assert detail.status_code == 200
    assert len(detail.json()["messages"]) == 2

    # 5. Deleting project detaches conversation without deleting chat history
    del_proj = client.delete(f"/v1/projects/{project_id}")
    assert del_proj.status_code == 200
    detail_after = client.get(f"/v1/conversations/{conv_id}")
    assert detail_after.status_code == 200
    assert detail_after.json()["conversation"]["project_id"] is None
    assert len(detail_after.json()["messages"]) == 2

    # 6. Deleting conversation removes it
    assert client.delete(f"/v1/conversations/{conv_id}").status_code == 200
    assert client.get(f"/v1/conversations/{conv_id}").status_code == 404


def test_workspace_cross_tenant_isolation() -> None:
    client, store = _make_workspace_client(auth_enabled=True)
    key_a, _ = store.create_api_key(tenant_id="tenant-a", name="a")
    key_b, _ = store.create_api_key(tenant_id="tenant-b", name="b")
    headers_a = {"Authorization": f"Bearer {key_a}"}
    headers_b = {"Authorization": f"Bearer {key_b}"}

    # Tenant A creates a project and conversation
    p_a = client.post("/v1/projects", headers=headers_a, json={"name": "Secret A"}).json()
    c_a = client.post(
        "/v1/conversations",
        headers=headers_a,
        json={"project_id": p_a["project_id"]},
    ).json()

    # Tenant B cannot see, message, or delete Tenant A's project or conversation
    assert client.get("/v1/projects", headers=headers_b).json() == []
    assert (
        client.get(f"/v1/conversations/{c_a['conversation_id']}", headers=headers_b).status_code
        == 404
    )
    assert (
        client.post(
            f"/v1/conversations/{c_a['conversation_id']}/messages",
            headers=headers_b,
            json={"content": "Snooping"},
        ).status_code
        == 404
    )
    assert client.delete(f"/v1/projects/{p_a['project_id']}", headers=headers_b).status_code == 404


def test_conversation_live_stage_sse_stream() -> None:
    client, _ = _make_workspace_client(auth_enabled=False)
    conv = client.post("/v1/conversations", json={"title": "New Chat"}).json()
    conv_id = conv["conversation_id"]

    events: list[str] = []
    with client.stream(
        "POST",
        f"/v1/conversations/{conv_id}/messages/stream",
        json={"content": "What is DNS?"},
    ) as resp:
        assert resp.status_code == 200
        assert resp.headers["content-type"].startswith("text/event-stream")
        for line in resp.iter_lines():
            if line.startswith("event: "):
                events.append(line.removeprefix("event: ").strip())

    assert "status" in events
    assert "chunk" in events
    assert events[-1] == "done"

    detail = client.get(f"/v1/conversations/{conv_id}").json()
    assert len(detail["messages"]) == 2
    assert detail["conversation"]["title"] == "What is DNS?"
