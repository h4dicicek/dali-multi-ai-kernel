"""Unit tests for SaaSStore (API keys + usage metering) and SlidingWindowRateLimiter."""

import time

from saas import SaaSStore, SlidingWindowRateLimiter, UsageRecord


def test_saas_store_api_key_lifecycle() -> None:
    store = SaaSStore(db_path=":memory:")
    raw_key, record = store.create_api_key(
        tenant_id="tenant-alpha",
        name="prod-key",
        rate_limit_per_minute=100,
    )

    assert raw_key.startswith("ak_live_")
    assert record.tenant_id == "tenant-alpha"
    assert record.is_active is True

    # Valid key verifies cleanly
    verified = store.verify_api_key(raw_key)
    assert verified is not None
    assert verified.key_id == record.key_id
    assert verified.rate_limit_per_minute == 100

    # Wrong key fails verification
    assert store.verify_api_key("ak_live_wrong_key") is None

    # Revoking key invalidates it immediately
    assert store.revoke_api_key(record.key_id) is True
    assert store.verify_api_key(raw_key) is None
    store.close()


def test_saas_store_usage_recording_and_summary() -> None:
    store = SaaSStore(db_path=":memory:")
    store.record_usage(
        UsageRecord(
            request_id="req-1",
            tenant_id="tenant-alpha",
            task_category="coding",
            strategy="quality",
            models="anthropic/claude-opus-5-5",
            input_tokens=100,
            output_tokens=200,
            estimated_cost_usd=0.005,
            latency_ms=400.0,
        )
    )
    store.record_usage(
        UsageRecord(
            request_id="req-2",
            tenant_id="tenant-alpha",
            task_category="reasoning",
            strategy="synthesize",
            models="deepseek/deepseek-v4-pro,gemini/gemini-4-neon",
            input_tokens=150,
            output_tokens=300,
            estimated_cost_usd=0.003,
            latency_ms=600.0,
        )
    )

    summary = store.get_usage_summary("tenant-alpha")
    assert summary.total_requests == 2
    assert summary.total_input_tokens == 250
    assert summary.total_output_tokens == 500
    assert summary.total_cost_usd == 0.008
    assert summary.avg_latency_ms == 500.0

    # Empty tenant returns clean zeros
    empty = store.get_usage_summary("tenant-unknown")
    assert empty.total_requests == 0
    assert empty.total_cost_usd == 0.0
    store.close()


def test_sliding_window_rate_limiter_enforces_limit_and_resets() -> None:
    limiter = SlidingWindowRateLimiter(window_seconds=0.05)

    allowed1, rem1 = limiter.check_and_record("tenant-a", limit=2)
    assert (allowed1, rem1) == (True, 1)

    allowed2, rem2 = limiter.check_and_record("tenant-a", limit=2)
    assert (allowed2, rem2) == (True, 0)

    # 3rd request within the window is rejected
    allowed3, rem3 = limiter.check_and_record("tenant-a", limit=2)
    assert (allowed3, rem3) == (False, 0)

    # Different tenant has its own independent quota
    allowed_b, rem_b = limiter.check_and_record("tenant-b", limit=2)
    assert (allowed_b, rem_b) == (True, 1)

    # After window expires, tenant-a is allowed again
    time.sleep(0.06)
    allowed4, rem4 = limiter.check_and_record("tenant-a", limit=2)
    assert (allowed4, rem4) == (True, 1)
