"""End-to-end SaaS API tests: Bearer auth, admin key management, rate limiting, and usage."""

from fastapi.testclient import TestClient

from api.app import create_app
from kernel.orchestrator import AIKernel
from kernel.providers import MockProvider
from saas import SaaSStore, SlidingWindowRateLimiter


def _make_saas_client() -> TestClient:
    providers = {
        "openai": MockProvider(name="openai", latency_ms=1.0),
        "anthropic": MockProvider(name="anthropic", latency_ms=1.0),
        "gemini": MockProvider(name="gemini", latency_ms=1.0),
        "deepseek": MockProvider(name="deepseek", latency_ms=1.0),
    }
    app = create_app(
        kernel=AIKernel(providers=providers),
        store=SaaSStore(db_path=":memory:"),
        rate_limiter=SlidingWindowRateLimiter(window_seconds=60.0),
        auth_enabled=True,
        admin_api_key="super-secret-admin",
    )
    return TestClient(app)


def test_saas_auth_usage_rate_limit_and_revocation_flow() -> None:
    client = _make_saas_client()

    # 1. Unauthenticated request is rejected with 401
    unauth = client.post(
        "/v1/orchestrate",
        json={"messages": [{"role": "user", "content": "Hello"}]},
    )
    assert unauth.status_code == 401

    # 2. Wrong admin key is rejected with 403
    bad_admin = client.post(
        "/v1/admin/keys",
        headers={"X-Admin-Key": "wrong"},
        json={"tenant_id": "acme", "name": "dev", "rate_limit_per_minute": 2},
    )
    assert bad_admin.status_code == 403

    # 3. Valid admin creates a tenant API key (limit: 2 req/min)
    created = client.post(
        "/v1/admin/keys",
        headers={"X-Admin-Key": "super-secret-admin"},
        json={"tenant_id": "acme", "name": "dev", "rate_limit_per_minute": 2},
    )
    assert created.status_code == 200
    key_data = created.json()
    api_key = key_data["api_key"]
    key_id = key_data["key_id"]
    headers = {"Authorization": f"Bearer {api_key}"}

    # 3b. Admin can list issued keys without exposing raw secrets
    listed = client.get("/v1/admin/keys", headers={"X-Admin-Key": "super-secret-admin"})
    assert listed.status_code == 200
    assert any(k["key_id"] == key_id and k["is_active"] is True for k in listed.json())

    # 4. Authenticated request succeeds and logs usage
    r1 = client.post(
        "/v1/orchestrate",
        headers=headers,
        json={"messages": [{"role": "user", "content": "Debug this Python function"}]},
    )
    assert r1.status_code == 200

    # 5. Usage endpoint reports the recorded request (counts as 2nd request in rate window)
    usage_resp = client.get("/v1/usage", headers=headers)
    assert usage_resp.status_code == 200
    usage = usage_resp.json()
    assert usage["tenant_id"] == "acme"
    assert usage["total_requests"] == 1
    assert usage["total_input_tokens"] > 0

    # 6. 3rd request within the same window hits 429 Too Many Requests
    r3 = client.post(
        "/v1/orchestrate",
        headers=headers,
        json={"messages": [{"role": "user", "content": "One more request"}]},
    )
    assert r3.status_code == 429

    # 7. Admin revokes key -> subsequent calls fail with 401
    revoke = client.delete(
        f"/v1/admin/keys/{key_id}",
        headers={"X-Admin-Key": "super-secret-admin"},
    )
    assert revoke.status_code == 200
    assert revoke.json()["revoked"] is True

    after_revoke = client.get("/v1/usage", headers=headers)
    assert after_revoke.status_code == 401
