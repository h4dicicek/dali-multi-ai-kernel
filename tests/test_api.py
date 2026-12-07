"""End-to-end tests for the FastAPI layer using TestClient."""

from fastapi.testclient import TestClient

from api.app import create_app
from kernel.orchestrator import AIKernel
from kernel.providers import MockProvider
from saas import SaaSStore


def _make_client() -> TestClient:
    providers = {
        "openai": MockProvider(name="openai", latency_ms=1.0),
        "anthropic": MockProvider(name="anthropic", latency_ms=1.0),
        "gemini": MockProvider(name="gemini", latency_ms=1.0),
        "deepseek": MockProvider(name="deepseek", latency_ms=1.0),
    }
    app = create_app(
        kernel=AIKernel(providers=providers),
        store=SaaSStore(db_path=":memory:"),
        auth_enabled=False,
    )
    return TestClient(app)


def test_playground_html_served_at_root() -> None:
    client = _make_client()
    resp = client.get("/")

    assert resp.status_code == 200
    assert "text/html" in resp.headers["content-type"]
    assert "AI Orchestration Kernel" in resp.text


def test_health_endpoint() -> None:
    client = _make_client()
    resp = client.get("/health")

    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["providers"]["openai"] == "closed"


def test_models_endpoint() -> None:
    client = _make_client()
    resp = client.get("/v1/models")

    assert resp.status_code == 200
    body = resp.json()
    assert body["object"] == "list"
    assert len(body["data"]) >= 4


def test_orchestrate_auto_and_synthesize() -> None:
    client = _make_client()

    # Smart single routing
    r1 = client.post(
        "/v1/orchestrate",
        json={
            "messages": [{"role": "user", "content": "Debug this Python FastAPI function"}],
            "strategy": "quality",
        },
    )
    assert r1.status_code == 200
    b1 = r1.json()
    assert b1["decision"]["task_category"] == "coding"
    assert len(b1["contributing_models"]) == 1
    assert b1["usage"]["input_tokens"] > 0

    # Parallel multi-model synthesis
    r2 = client.post(
        "/v1/orchestrate",
        json={
            "messages": [
                {"role": "user", "content": "Design a SaaS architecture and compare trade-offs"}
            ],
            "strategy": "synthesize",
        },
    )
    assert r2.status_code == 200
    b2 = r2.json()
    assert b2["decision"]["strategy"] == "synthesize"
    assert len(b2["contributing_models"]) == 2


def test_openai_compatible_chat_completions() -> None:
    client = _make_client()
    resp = client.post(
        "/v1/chat/completions",
        json={
            "model": "auto:synthesize",
            "messages": [
                {"role": "user", "content": "Compare microservices vs monolith architecture"}
            ],
        },
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["object"] == "chat.completion"
    assert body["id"].startswith("chatcmpl-")
    assert len(body["choices"]) == 1
    assert body["choices"][0]["message"]["role"] == "assistant"
    assert body["usage"]["total_tokens"] > 0
    assert "," in body["model"]  # Both contributing models reported
