"""SQLite-backed store for tenant API keys and usage metering.

Security best practice: raw API keys are NEVER stored in the database;
only their SHA-256 hex digest is persisted.
"""

from __future__ import annotations

import hashlib
import secrets
import sqlite3
import threading
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from pydantic import BaseModel


def hash_api_key(raw_key: str) -> str:
    """Return the SHA-256 hex digest of a raw API key."""
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


class TenantKeyRecord(BaseModel):
    """Persisted metadata for a tenant's API key (excluding the raw secret)."""

    key_id: str
    tenant_id: str
    name: str
    rate_limit_per_minute: int = 60
    monthly_budget_usd: float | None = None
    is_active: bool = True
    created_at: str


class UsageRecord(BaseModel):
    """Single request execution record for SaaS metering and analytics."""

    request_id: str
    tenant_id: str
    task_category: str
    strategy: str
    models: str  # Comma-separated contributing model IDs
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: float
    latency_ms: float
    fallback_used: bool = False
    created_at: str = ""


class UsageSummary(BaseModel):
    """Aggregated usage statistics for a tenant."""

    tenant_id: str
    total_requests: int
    total_input_tokens: int
    total_output_tokens: int
    total_cost_usd: float
    avg_latency_ms: float


class SaaSStore:
    """Lightweight SQLite store for API keys and usage logs (supports ':memory:')."""

    def __init__(self, db_path: str | Path = "data/saas.db") -> None:
        self.db_path = str(db_path)
        self._lock = threading.Lock()
        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        if self.db_path != ":memory:":
            self._conn.execute("PRAGMA journal_mode=WAL")
        self._init_schema()

    def _init_schema(self) -> None:
        with self._conn:
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS api_keys (
                    key_id TEXT PRIMARY KEY,
                    tenant_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    key_hash TEXT NOT NULL UNIQUE,
                    rate_limit_per_minute INTEGER NOT NULL DEFAULT 60,
                    monthly_budget_usd REAL,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS usage_logs (
                    request_id TEXT PRIMARY KEY,
                    tenant_id TEXT NOT NULL,
                    task_category TEXT NOT NULL,
                    strategy TEXT NOT NULL,
                    models TEXT NOT NULL,
                    input_tokens INTEGER NOT NULL,
                    output_tokens INTEGER NOT NULL,
                    estimated_cost_usd REAL NOT NULL,
                    latency_ms REAL NOT NULL,
                    fallback_used INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_usage_tenant ON usage_logs(tenant_id);
                """
            )
            # Safe migration for existing SQLite databases created in v0.2.x
            cols = {
                row["name"] for row in self._conn.execute("PRAGMA table_info(api_keys)").fetchall()
            }
            if "monthly_budget_usd" not in cols:
                self._conn.execute("ALTER TABLE api_keys ADD COLUMN monthly_budget_usd REAL")

    def create_api_key(
        self,
        *,
        tenant_id: str,
        name: str = "default",
        rate_limit_per_minute: int = 60,
        monthly_budget_usd: float | None = None,
    ) -> tuple[str, TenantKeyRecord]:
        """Generate a new API key, persist only its hash, and return (raw_key, record)."""
        raw_key = f"ak_live_{secrets.token_urlsafe(32)}"
        key_id = uuid4().hex[:12]
        created_at = datetime.now(UTC).isoformat()

        with self._lock, self._conn:
            self._conn.execute(
                """
                INSERT INTO api_keys (
                    key_id, tenant_id, name, key_hash,
                    rate_limit_per_minute, monthly_budget_usd, is_active, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (
                    key_id,
                    tenant_id,
                    name,
                    hash_api_key(raw_key),
                    rate_limit_per_minute,
                    monthly_budget_usd,
                    created_at,
                ),
            )

        record = TenantKeyRecord(
            key_id=key_id,
            tenant_id=tenant_id,
            name=name,
            rate_limit_per_minute=rate_limit_per_minute,
            monthly_budget_usd=monthly_budget_usd,
            is_active=True,
            created_at=created_at,
        )
        return raw_key, record

    def verify_api_key(self, raw_key: str) -> TenantKeyRecord | None:
        """Validate a raw API key and return its active TenantKeyRecord, or None."""
        with self._lock:
            row = self._conn.execute(
                """
                SELECT key_id, tenant_id, name, rate_limit_per_minute,
                       monthly_budget_usd, is_active, created_at
                FROM api_keys
                WHERE key_hash = ? AND is_active = 1
                """,
                (hash_api_key(raw_key),),
            ).fetchone()
        if row is None:
            return None
        return TenantKeyRecord(
            key_id=row["key_id"],
            tenant_id=row["tenant_id"],
            name=row["name"],
            rate_limit_per_minute=row["rate_limit_per_minute"],
            monthly_budget_usd=row["monthly_budget_usd"],
            is_active=bool(row["is_active"]),
            created_at=row["created_at"],
        )

    def revoke_api_key(self, key_id: str) -> bool:
        """Deactivate an API key by its key_id."""
        with self._lock, self._conn:
            cursor = self._conn.execute(
                "UPDATE api_keys SET is_active = 0 WHERE key_id = ?",
                (key_id,),
            )
        return cursor.rowcount > 0

    def list_api_keys(self, tenant_id: str | None = None) -> list[TenantKeyRecord]:
        """List API key metadata records (never exposing hashes or secrets)."""
        with self._lock:
            if tenant_id is not None:
                rows = self._conn.execute(
                    """
                    SELECT key_id, tenant_id, name, rate_limit_per_minute,
                           monthly_budget_usd, is_active, created_at
                    FROM api_keys
                    WHERE tenant_id = ?
                    ORDER BY rowid DESC
                    """,
                    (tenant_id,),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    """
                    SELECT key_id, tenant_id, name, rate_limit_per_minute,
                           monthly_budget_usd, is_active, created_at
                    FROM api_keys
                    ORDER BY rowid DESC
                    """
                ).fetchall()

        return [
            TenantKeyRecord(
                key_id=row["key_id"],
                tenant_id=row["tenant_id"],
                name=row["name"],
                rate_limit_per_minute=int(row["rate_limit_per_minute"]),
                monthly_budget_usd=row["monthly_budget_usd"],
                is_active=bool(row["is_active"]),
                created_at=row["created_at"],
            )
            for row in rows
        ]

    def record_usage(self, record: UsageRecord) -> None:
        """Persist a single request's usage metrics."""
        created_at = record.created_at or datetime.now(UTC).isoformat()
        with self._lock, self._conn:
            self._conn.execute(
                """
                INSERT INTO usage_logs (
                    request_id, tenant_id, task_category, strategy, models,
                    input_tokens, output_tokens, estimated_cost_usd,
                    latency_ms, fallback_used, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.request_id,
                    record.tenant_id,
                    record.task_category,
                    record.strategy,
                    record.models,
                    record.input_tokens,
                    record.output_tokens,
                    record.estimated_cost_usd,
                    record.latency_ms,
                    int(record.fallback_used),
                    created_at,
                ),
            )

    def get_usage_summary(self, tenant_id: str) -> UsageSummary:
        """Return aggregated token, cost, and latency metrics for a tenant."""
        with self._lock:
            row = self._conn.execute(
                """
                SELECT
                    COUNT(*) AS total_requests,
                    COALESCE(SUM(input_tokens), 0) AS total_input_tokens,
                    COALESCE(SUM(output_tokens), 0) AS total_output_tokens,
                    COALESCE(SUM(estimated_cost_usd), 0.0) AS total_cost_usd,
                    COALESCE(AVG(latency_ms), 0.0) AS avg_latency_ms
                FROM usage_logs
                WHERE tenant_id = ?
                """,
                (tenant_id,),
            ).fetchone()
        return UsageSummary(
            tenant_id=tenant_id,
            total_requests=int(row["total_requests"]),
            total_input_tokens=int(row["total_input_tokens"]),
            total_output_tokens=int(row["total_output_tokens"]),
            total_cost_usd=round(float(row["total_cost_usd"]), 6),
            avg_latency_ms=round(float(row["avg_latency_ms"]), 2),
        )

    def get_monthly_spend_usd(self, tenant_id: str) -> float:
        """Return total USD spend for a tenant during the current UTC calendar month."""
        current_month_prefix = datetime.now(UTC).strftime("%Y-%m")
        with self._lock:
            row = self._conn.execute(
                """
                SELECT COALESCE(SUM(estimated_cost_usd), 0.0) AS monthly_cost_usd
                FROM usage_logs
                WHERE tenant_id = ? AND substr(created_at, 1, 7) = ?
                """,
                (tenant_id, current_month_prefix),
            ).fetchone()
        return round(float(row["monthly_cost_usd"]), 6)

    def get_usage_history(self, tenant_id: str, limit: int = 20) -> list[UsageRecord]:
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT request_id, tenant_id, task_category, strategy, models,
                    input_tokens, output_tokens, estimated_cost_usd,
                    latency_ms, fallback_used, created_at
                FROM usage_logs
                WHERE tenant_id = ?
                ORDER BY rowid DESC
                LIMIT ?
                """,
                (tenant_id, limit),
            ).fetchall()

        return [
            UsageRecord(
                request_id=row["request_id"],
                tenant_id=row["tenant_id"],
                task_category=row["task_category"],
                strategy=row["strategy"],
                models=row["models"],
                input_tokens=row["input_tokens"],
                output_tokens=row["output_tokens"],
                estimated_cost_usd=row["estimated_cost_usd"],
                latency_ms=row["latency_ms"],
                fallback_used=row["fallback_used"],
                created_at=row["created_at"],
            )
            for row in rows
        ]

    def close(self) -> None:
        """Close the underlying SQLite connection."""
        self._conn.close()
