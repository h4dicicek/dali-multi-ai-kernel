"""Tests for multimodal image/document attachments, provider payloads, and UI side panel."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from api.app import create_app
from kernel.cache import TTLResponseCache
from kernel.orchestrator import AIKernel
from kernel.providers import MockProvider
from kernel.providers.anthropic import AnthropicProvider
from kernel.providers.gemini import GeminiProvider
from kernel.providers.openai_compat import OpenAICompatibleProvider
from kernel.types import Attachment, KernelRequest, Message, Role
from saas import SaaSStore


def test_openai_payload_formats_image_and_document_attachments() -> None:
    provider = OpenAICompatibleProvider(api_key="test-key")
    req = KernelRequest(
        messages=[
            Message(
                role=Role.USER,
                content="Review these files",
                attachments=[
                    Attachment(
                        name="arch.png",
                        mime_type="image/png",
                        kind="image",
                        data_base64="iVBORw0KGgo=",
                    ),
                    Attachment(
                        name="notes.md",
                        mime_type="text/markdown",
                        kind="document",
                        text_content="# Hello World",
                    ),
                ],
            )
        ]
    )
    payload = provider._build_payload(req, "gpt-5.4")
    content = payload["messages"][0]["content"]
    assert isinstance(content, list)
    assert content[0]["type"] == "text"
    assert '<attached_file name="notes.md"' in content[0]["text"]
    assert content[1]["type"] == "image_url"
    assert content[1]["image_url"]["url"] == "data:image/png;base64,iVBORw0KGgo="


def test_anthropic_and_gemini_payloads_include_multimodal_blocks() -> None:
    req = KernelRequest(
        messages=[
            Message(
                role=Role.USER,
                content="Inspect PDF and screenshot",
                attachments=[
                    Attachment(
                        name="shot.jpg",
                        mime_type="image/jpeg",
                        kind="image",
                        data_base64="/9j/4AAQ",
                    ),
                    Attachment(
                        name="spec.pdf",
                        mime_type="application/pdf",
                        kind="document",
                        data_base64="JVBERi0x",
                    ),
                ],
            )
        ]
    )
    anth_payload = AnthropicProvider(api_key="k")._build_payload(req, "claude-opus-4-6")
    anth_blocks = anth_payload["messages"][0]["content"]
    assert anth_blocks[0]["type"] == "image"
    assert anth_blocks[1]["type"] == "document"
    assert anth_blocks[2]["type"] == "text"

    gem_payload = GeminiProvider(api_key="k")._build_payload(req)
    gem_parts = gem_payload["contents"][0]["parts"]
    assert gem_parts[0]["text"] == "Inspect PDF and screenshot"
    assert gem_parts[1]["inlineData"]["mimeType"] == "image/jpeg"
    assert gem_parts[2]["inlineData"]["mimeType"] == "application/pdf"


def test_cache_key_differentiates_attachments() -> None:
    req_a = KernelRequest(
        messages=[
            Message(
                role=Role.USER,
                content="Analyze",
                attachments=[
                    Attachment(
                        name="a.txt",
                        mime_type="text/plain",
                        kind="document",
                        text_content="alpha",
                    )
                ],
            )
        ]
    )
    req_b = KernelRequest(
        messages=[
            Message(
                role=Role.USER,
                content="Analyze",
                attachments=[
                    Attachment(
                        name="a.txt",
                        mime_type="text/plain",
                        kind="document",
                        text_content="beta",
                    )
                ],
            )
        ]
    )
    assert TTLResponseCache.make_key(req_a) != TTLResponseCache.make_key(req_b)


def test_conversation_accepts_valid_attachment_and_rejects_disallowed_mime(
    tmp_path: Path,
) -> None:
    app = create_app(
        kernel=AIKernel(providers={"openai": MockProvider(name="openai", latency_ms=1.0)}),
        store=SaaSStore(db_path=tmp_path / "att.db"),
        auth_enabled=False,
    )
    client = TestClient(app)

    conv_id = client.post("/v1/conversations", json={"title": "Files"}).json()["conversation_id"]

    ok_res = client.post(
        f"/v1/conversations/{conv_id}/messages",
        json={
            "content": "Summarize this file",
            "attachments": [
                {
                    "name": "readme.txt",
                    "mime_type": "text/plain",
                    "kind": "document",
                    "text_content": "Dali Multi-AI Kernel notes",
                }
            ],
        },
    )
    assert ok_res.status_code == 200
    assert "[Attachments: readme.txt]" in ok_res.json()["user_message"]["content"]

    bad_res = client.post(
        f"/v1/conversations/{conv_id}/messages",
        json={
            "content": "Run this",
            "attachments": [
                {
                    "name": "payload.exe",
                    "mime_type": "application/x-msdownload",
                    "kind": "document",
                    "data_base64": "TVqQ",
                }
            ],
        },
    )
    assert bad_res.status_code == 400


def test_ui_exposes_attachment_controls_and_sandboxed_side_panel(tmp_path: Path) -> None:
    app = create_app(
        kernel=AIKernel(providers={"openai": MockProvider(name="openai", latency_ms=1.0)}),
        store=SaaSStore(db_path=tmp_path / "ui.db"),
        auth_enabled=False,
    )
    client = TestClient(app)

    html = client.get("/").text
    app_js = client.get("/static/app.js").text
    assert 'id="attachBtn"' in html
    assert 'id="fileInput"' in html
    assert 'id="dropOverlay"' in html
    assert 'id="sidePanel"' in html
    assert 'id="sidePanelToggleBtn"' in html
    assert 'id="clearAllChatsBtn"' in html
    assert 'id="projectMenu"' in html
    assert 'id="importProjectBtn"' in html
    assert 'sandbox", "allow-scripts"' in app_js


def test_store_delete_all_conversations_respects_project_and_tenant(tmp_path: Path) -> None:
    store = SaaSStore(db_path=tmp_path / "bulk.db")
    p1 = store.create_project(tenant_id="t1", name="Alpha")
    c1 = store.create_conversation(tenant_id="t1", title="In Alpha", project_id=p1.project_id)
    c2 = store.create_conversation(tenant_id="t1", title="Standalone")
    other = store.create_conversation(tenant_id="t2", title="Other Tenant")
    store.add_chat_message(
        tenant_id="t1", conversation_id=c1.conversation_id, role="user", content="hi"
    )

    assert store.delete_all_conversations("t1", project_id=p1.project_id) == 1
    assert store.get_conversation("t1", c1.conversation_id) is None
    assert store.get_conversation("t1", c2.conversation_id) is not None
    assert store.get_conversation("t2", other.conversation_id) is not None

    assert store.delete_all_conversations("t1") == 1
    assert store.list_conversations("t1") == []
    assert store.get_conversation("t2", other.conversation_id) is not None
    store.close()


def test_project_export_import_and_bulk_delete_endpoints(tmp_path: Path) -> None:
    app = create_app(
        kernel=AIKernel(providers={"openai": MockProvider(name="openai", latency_ms=1.0)}),
        store=SaaSStore(db_path=tmp_path / "exp.db"),
        auth_enabled=False,
    )
    client = TestClient(app)

    proj = client.post(
        "/v1/projects",
        json={"name": "SecOps", "description": "Audit", "system_prompt": "Be concise."},
    ).json()
    conv = client.post(
        "/v1/conversations",
        json={"title": "Check 1", "project_id": proj["project_id"]},
    ).json()
    client.post(f"/v1/conversations/{conv['conversation_id']}/messages", json={"content": "Hello"})

    exp = client.get(f"/v1/projects/{proj['project_id']}/export")
    assert exp.status_code == 200
    bundle = exp.json()
    assert bundle["format"] == "dali-project-v1"
    assert bundle["name"] == "SecOps"
    assert len(bundle["conversations"]) == 1
    assert len(bundle["conversations"][0]["messages"]) == 2

    imp = client.post("/v1/projects/import", json=bundle)
    assert imp.status_code == 200
    imported_id = imp.json()["project_id"]
    assert imported_id != proj["project_id"]

    cleared = client.delete(f"/v1/conversations?project_id={proj['project_id']}")
    assert cleared.status_code == 200
    assert cleared.json()["deleted_count"] == 1
