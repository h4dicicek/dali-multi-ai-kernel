"""Tests for OpenAI-compatible Server-Sent Events (SSE) streaming."""

import json

from fastapi.testclient import TestClient

from api.app import create_app
from kernel.orchestrator import AIKernel
from kernel.providers import MockProvider
from saas import SaaSStore


def test_chat_completions_sse_streaming() -> None:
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
        auth_enabled=False,
    )
    client = TestClient(app)

    with client.stream(
        "POST",
        "/v1/chat/completions",
        json={
            "model": "auto:synthesize",
            "stream": True,
            "messages": [{"role": "user", "content": "Explain SSE streaming briefly"}],
        },
    ) as resp:
        assert resp.status_code == 200
        assert resp.headers["content-type"].startswith("text/event-stream")
        lines = [line for line in resp.iter_lines() if line.startswith("data: ")]

    assert lines[-1] == "data: [DONE]"
    chunks = [json.loads(line.removeprefix("data: ")) for line in lines[:-1]]

    # First chunk announces assistant role
    assert chunks[0]["object"] == "chat.completion.chunk"
    assert chunks[0]["choices"][0]["delta"]["role"] == "assistant"

    # Middle chunks reassemble the full response content
    reassembled = "".join(c["choices"][0]["delta"].get("content", "") for c in chunks)
    assert len(reassembled) > 0

    # Last data chunk signals finish_reason="stop"
    assert chunks[-1]["choices"][0]["finish_reason"] == "stop"

    # Usage was still metered in SQLite
    summary = store.get_usage_summary("local")
    assert summary.total_requests == 1
