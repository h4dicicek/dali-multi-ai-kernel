"""Tests for production middleware: X-Request-ID propagation, CORS headers, and JSON logging."""

import json
import logging

from fastapi.testclient import TestClient

from api.app import create_app
from config import Settings
from kernel.orchestrator import AIKernel
from kernel.providers import MockProvider
from saas import SaaSStore


def _make_prod_client() -> TestClient:
    settings = Settings(
        _env_file=None,  # type: ignore[call-arg]
        cors_origins="https://app.example.com,http://localhost:3000",
    )
    app = create_app(
        kernel=AIKernel(providers={"openai": MockProvider(name="openai", latency_ms=1.0)}),
        settings=settings,
        store=SaaSStore(db_path=":memory:"),
        auth_enabled=False,
    )
    return TestClient(app)


def test_request_id_header_generated_and_preserved(caplog: logging.LogRecord) -> None:
    client = _make_prod_client()

    with caplog.at_level(logging.INFO, logger="ai_kernel.access"):  # type: ignore[attr-defined]
        r1 = client.get("/health")
        assert r1.status_code == 200
        assert len(r1.headers["x-request-id"]) == 32

        r2 = client.get("/health", headers={"X-Request-ID": "trace-abc-123"})
        assert r2.status_code == 200
        assert r2.headers["x-request-id"] == "trace-abc-123"

    records = [json.loads(rec.message) for rec in caplog.records]  # type: ignore[attr-defined]
    assert any(
        entry["request_id"] == "trace-abc-123" and entry["status_code"] == 200 for entry in records
    )


def test_cors_headers_applied_for_allowed_origin() -> None:
    client = _make_prod_client()
    resp = client.get("/health", headers={"Origin": "https://app.example.com"})

    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") == "https://app.example.com"
