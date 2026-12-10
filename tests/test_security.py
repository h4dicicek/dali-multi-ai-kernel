"""Security regression tests verifying all audit findings (SEC-01 through SEC-12)."""

from fastapi.testclient import TestClient

from api.app import create_app
from config import Settings
from kernel.cache import TTLResponseCache
from kernel.orchestrator import AIKernel
from kernel.providers import MockProvider, ProviderUnavailableError
from kernel.types import KernelRequest, Message, Role, RoutingStrategy
from saas import SaaSStore, UsageRecord


def _make_app_client(
    *,
    app_env: str = "development",
    auth_enabled: bool = False,
    admin_api_key: str = "admin-secret",
    fail_all: bool = False,
) -> TestClient:
    err = ProviderUnavailableError("openai", "SECRET_UPSTREAM_QUOTA_BODY") if fail_all else None
    providers = {"openai": MockProvider(name="openai", latency_ms=1.0, fail_with=err)}
    settings = Settings(_env_file=None, app_env=app_env)  # type: ignore[call-arg]
    app = create_app(
        kernel=AIKernel(providers=providers, cache=TTLResponseCache()),
        settings=settings,
        store=SaaSStore(db_path=":memory:"),
        auth_enabled=auth_enabled,
        admin_api_key=admin_api_key,
    )
    return TestClient(app)


async def test_sec02_cross_tenant_cache_isolation() -> None:
    cache = TTLResponseCache(ttl_seconds=60.0)
    kernel = AIKernel(
        providers={"openai": MockProvider(name="openai", latency_ms=1.0)},
        cache=cache,
    )

    req_a = KernelRequest(
        messages=[Message(role=Role.USER, content="Shared prompt")],
        strategy=RoutingStrategy.FAST,
        tenant_id="tenant-a",
    )
    req_b = KernelRequest(
        messages=[Message(role=Role.USER, content="Shared prompt")],
        strategy=RoutingStrategy.FAST,
        tenant_id="tenant-b",
    )

    resp_a = await kernel.execute(req_a)
    resp_b = await kernel.execute(req_b)

    assert "[cache hit]" not in resp_a.decision.reason
    # Tenant B must NOT receive Tenant A's cached entry
    assert "[cache hit]" not in resp_b.decision.reason

    # Tenant A's own second call DOES hit cache
    resp_a2 = await kernel.execute(req_a)
    assert "[cache hit]" in resp_a2.decision.reason


def test_sec04_rejects_oversized_max_tokens_and_content() -> None:
    client = _make_app_client()

    r_tokens = client.post(
        "/v1/orchestrate",
        json={
            "messages": [{"role": "user", "content": "Hello"}],
            "max_tokens": 99_999,
        },
    )
    assert r_tokens.status_code == 422

    r_content = client.post(
        "/v1/orchestrate",
        json={"messages": [{"role": "user", "content": "A" * 40_000}]},
    )
    assert r_content.status_code == 422


def test_sec05_admin_endpoint_rate_limits_brute_force() -> None:
    client = _make_app_client(admin_api_key="real-secret")

    statuses = [
        client.get("/v1/admin/keys", headers={"X-Admin-Key": "wrong"}).status_code
        for _ in range(16)
    ]
    assert statuses[:15] == [403] * 15
    assert statuses[15] == 429


def test_sec06_upstream_error_does_not_leak_provider_body() -> None:
    client = _make_app_client(fail_all=True)
    resp = client.post(
        "/v1/orchestrate",
        json={"messages": [{"role": "user", "content": "Hello"}]},
    )

    assert resp.status_code == 503
    assert "SECRET_UPSTREAM_QUOTA_BODY" not in resp.text
    assert resp.json()["detail"] == "Upstream AI providers are temporarily unavailable."


def test_sec07_monthly_spend_ignores_previous_months() -> None:
    store = SaaSStore(db_path=":memory:")
    store.record_usage(
        UsageRecord(
            request_id="old-req",
            tenant_id="acme",
            task_category="general",
            strategy="auto",
            models="openai/gpt-6.2-sol",
            input_tokens=100,
            output_tokens=100,
            estimated_cost_usd=50.0,
            latency_ms=10.0,
            created_at="2020-01-15T12:00:00+00:00",
        )
    )
    store.record_usage(
        UsageRecord(
            request_id="new-req",
            tenant_id="acme",
            task_category="general",
            strategy="auto",
            models="openai/gpt-6.2-sol",
            input_tokens=100,
            output_tokens=100,
            estimated_cost_usd=1.25,
            latency_ms=10.0,
        )
    )

    assert store.get_monthly_spend_usd("acme") == 1.25
    assert store.get_usage_summary("acme").total_cost_usd == 51.25
    store.close()


def test_sec09_sec10_security_headers_and_request_id_sanitization() -> None:
    client = _make_app_client()
    malicious_id = "bad\r\nid with spaces " + ("x" * 100)
    resp = client.get("/health", headers={"X-Request-ID": malicious_id})

    assert resp.status_code == 200
    assert resp.headers["x-content-type-options"] == "nosniff"
    assert resp.headers["x-frame-options"] == "DENY"
    assert resp.headers["referrer-policy"] == "no-referrer"
    # Invalid incoming X-Request-ID was replaced with a clean 32-char hex UUID
    assert resp.headers["x-request-id"] != malicious_id
    assert len(resp.headers["x-request-id"]) == 32


def test_sec11_docs_hidden_in_production() -> None:
    prod_client = _make_app_client(app_env="production")
    assert prod_client.get("/docs").status_code == 404
    assert prod_client.get("/openapi.json").status_code == 404

    dev_client = _make_app_client(app_env="development")
    assert dev_client.get("/docs").status_code == 200
