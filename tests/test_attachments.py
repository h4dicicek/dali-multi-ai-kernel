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
    assert 'id="attachBtn"' in html
    assert 'id="fileInput"' in html
    assert 'id="dropOverlay"' in html
    assert 'id="sidePanel"' in html
    assert 'id="sidePanelToggleBtn"' in html
    assert 'sandbox", "allow-scripts"' in html
