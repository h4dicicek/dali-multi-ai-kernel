"""Tests for real model cost calculation, tenant budget caps (HTTP 402), and usage history."""

from fastapi.testclient import TestClient

from api.app import create_app
from kernel.orchestrator import AIKernel
from kernel.providers import BaseProvider, MockProvider, ProviderResult
from kernel.registry import ModelProfile, ModelRegistry
from kernel.types import KernelRequest, Message, Role, TaskCategory, UsageMetrics
from saas import SaaSStore, SlidingWindowRateLimiter


class _ZeroCostProvider(BaseProvider):
    """Simulates a real HTTP provider that returns token counts but 0.0 cost."""

    @property
    def name(self) -> str:
        return "openai"

    async def generate(self, request: KernelRequest, model: str) -> ProviderResult:
        return ProviderResult(
            provider="openai",
            model=model,
            content="Calculated response",
            usage=UsageMetrics(input_tokens=1000, output_tokens=500, estimated_cost_usd=0.0),
        )


async def test_kernel_computes_real_cost_from_model_profile() -> None:
    profile = ModelProfile(
        model_id="openai/gpt-6.2-sol",
        provider="openai",
        model_name="gpt-6.2-sol",
        capabilities={TaskCategory.GENERAL: 0.95},
        cost_per_1k_input=0.0025,
        cost_per_1k_output=0.01,
    )
    assert profile.estimate_cost(1000, 500) == 0.0075

    kernel = AIKernel(
        providers={"openai": _ZeroCostProvider()},
        registry=ModelRegistry([profile]),
    )
    resp = await kernel.execute(KernelRequest(messages=[Message(role=Role.USER, content="Hi")]))
    assert resp.usage.estimated_cost_usd == 0.0075


def test_budget_cap_returns_402_and_history_returns_newest_first() -> None:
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
        rate_limiter=SlidingWindowRateLimiter(window_seconds=60.0),
        auth_enabled=True,
        admin_api_key="admin-secret",
    )
    client = TestClient(app)

    # Create a tenant key with $0.00015 budget (2 mock calls = $0.0002 -> 3rd blocked with 402)
    created = client.post(
        "/v1/admin/keys",
        headers={"X-Admin-Key": "admin-secret"},
        json={
            "tenant_id": "budget-tenant",
            "name": "capped",
            "rate_limit_per_minute": 50,
            "monthly_budget_usd": 0.00015,
        },
    )
    assert created.status_code == 200
    assert created.json()["monthly_budget_usd"] == 0.00015
    headers = {"Authorization": f"Bearer {created.json()['api_key']}"}

    # 1st & 2nd requests succeed ($0.0001 each -> total $0.0002 >= $0.00015)
    r1 = client.post(
        "/v1/orchestrate",
        headers=headers,
        json={"messages": [{"role": "user", "content": "First question"}]},
    )
    assert r1.status_code == 200

    r2 = client.post(
        "/v1/orchestrate",
        headers=headers,
        json={"messages": [{"role": "user", "content": "Second question"}]},
    )
    assert r2.status_code == 200

    # 3rd request hits HTTP 402 Payment Required (budget exceeded)
    r3 = client.post(
        "/v1/orchestrate",
        headers=headers,
        json={"messages": [{"role": "user", "content": "Third question"}]},
    )
    assert r3.status_code == 402

    # Tenant can STILL inspect their own usage history even after hitting budget cap
    hist = client.get("/v1/usage/history?limit=10", headers=headers)
    assert hist.status_code == 200
    records = hist.json()
    assert len(records) == 2
    assert records[0]["request_id"] == r2.json()["request_id"]  # newest first
    assert records[1]["request_id"] == r1.json()["request_id"]
