"""FastAPI dependencies for SaaS API key authentication, rate limiting, and admin access."""

from __future__ import annotations

import secrets
from dataclasses import dataclass

from fastapi import HTTPException, Request

from saas import SaaSStore, SlidingWindowRateLimiter


@dataclass(frozen=True)
class TenantContext:
    """Resolved tenant identity for the current HTTP request."""

    tenant_id: str
    key_id: str | None = None
    rate_limit_per_minute: int = 60


def require_tenant(request: Request) -> TenantContext:
    """Authenticate Bearer API key and enforce per-tenant rate limits when auth is enabled."""
    if not getattr(request.app.state, "auth_enabled", False):
        return TenantContext(tenant_id="local", rate_limit_per_minute=1000)

    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing Bearer API key.")

    raw_key = auth_header.removeprefix("Bearer ").strip()
    store: SaaSStore = request.app.state.store
    record = store.verify_api_key(raw_key)
    if record is None:
        raise HTTPException(status_code=401, detail="Invalid or revoked API key.")

    limiter: SlidingWindowRateLimiter = request.app.state.rate_limiter
    allowed, _remaining = limiter.check_and_record(
        record.tenant_id,
        limit=record.rate_limit_per_minute,
    )
    if not allowed:
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Try again later.")

    return TenantContext(
        tenant_id=record.tenant_id,
        key_id=record.key_id,
        rate_limit_per_minute=record.rate_limit_per_minute,
    )


def require_admin(request: Request) -> None:
    """Protect admin key-management endpoints with constant-time X-Admin-Key validation."""
    expected: str = getattr(request.app.state, "admin_api_key", "")
    provided = request.headers.get("X-Admin-Key", "")
    if not expected or not secrets.compare_digest(provided, expected):
        raise HTTPException(status_code=403, detail="Invalid or unconfigured admin API key.")
