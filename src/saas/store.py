"""SQLite-backed store for tenant API keys and usage metering.

Security best practice: raw API keys are NEVER stored in the database;
only their SHA-256 hex digest is persisted.
"""

from __future__ import annotations

import hashlib
import json
import secrets
import sqlite3
import threading
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from pydantic import BaseModel, Field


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


class ProjectRecord(BaseModel):
    """A tenant-scoped project grouping conversations with shared instructions."""

    project_id: str
    tenant_id: str
    name: str
    description: str = ""
    system_prompt: str = ""
    created_at: str


class ConversationRecord(BaseModel):
    """Persistent conversation metadata belonging to a tenant (and optionally a project)."""

    conversation_id: str
    tenant_id: str
    project_id: str | None = None
    title: str
    is_pinned: bool = False
    created_at: str
    updated_at: str


class ChatMessageRecord(BaseModel):
    """A single persisted user or assistant message in a conversation."""

    id: int
    conversation_id: str
    role: str
    content: str
    models: str = ""
    task_category: str = ""
    execution_mode: str = ""
    cost_usd: float = 0.0
    latency_ms: float = 0.0
    created_at: str
    attachments: list[dict[str, object]] = Field(default_factory=list)
    candidates: list[dict[str, object]] = Field(default_factory=list)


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

                CREATE TABLE IF NOT EXISTS projects (
                    project_id TEXT PRIMARY KEY,
                    tenant_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    system_prompt TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_projects_tenant ON projects(tenant_id);

                CREATE TABLE IF NOT EXISTS conversations (
                    conversation_id TEXT PRIMARY KEY,
                    tenant_id TEXT NOT NULL,
                    project_id TEXT,
                    title TEXT NOT NULL,
                    is_pinned INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_conv_tenant ON conversations(tenant_id);

                CREATE TABLE IF NOT EXISTS chat_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    models TEXT NOT NULL DEFAULT '',
                    task_category TEXT NOT NULL DEFAULT '',
                    execution_mode TEXT NOT NULL DEFAULT '',
                    cost_usd REAL NOT NULL DEFAULT 0.0,
                    latency_ms REAL NOT NULL DEFAULT 0.0,
                    candidates_json TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_msg_conv ON chat_messages(conversation_id);

                CREATE TABLE IF NOT EXISTS chat_attachments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    message_id INTEGER NOT NULL,
                    conversation_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    mime_type TEXT NOT NULL,
                    kind TEXT NOT NULL DEFAULT 'document',
                    data_base64 TEXT,
                    text_content TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_att_conv ON chat_attachments(conversation_id);
                """
            )
            # Safe migration for existing SQLite databases created in v0.2.x
            cols = {
                row["name"] for row in self._conn.execute("PRAGMA table_info(api_keys)").fetchall()
            }
            if "monthly_budget_usd" not in cols:
                self._conn.execute("ALTER TABLE api_keys ADD COLUMN monthly_budget_usd REAL")
            conv_cols = {
                row["name"]
                for row in self._conn.execute("PRAGMA table_info(conversations)").fetchall()
            }
            if "is_pinned" not in conv_cols:
                self._conn.execute(
                    "ALTER TABLE conversations ADD COLUMN is_pinned INTEGER NOT NULL DEFAULT 0"
                )
            msg_cols = {
                row["name"]
                for row in self._conn.execute("PRAGMA table_info(chat_messages)").fetchall()
            }
            if "candidates_json" not in msg_cols:
                self._conn.execute(
                    "ALTER TABLE chat_messages "
                    "ADD COLUMN candidates_json TEXT NOT NULL DEFAULT '[]'"
                )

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

    # --- Projects & Persistent Conversations ---

    def create_project(
        self,
        *,
        tenant_id: str,
        name: str,
        description: str = "",
        system_prompt: str = "",
    ) -> ProjectRecord:
        """Create a new tenant-scoped project workspace."""
        project_id = f"proj_{uuid4().hex[:10]}"
        created_at = datetime.now(UTC).isoformat()
        with self._lock, self._conn:
            self._conn.execute(
                """
                INSERT INTO projects (
                    project_id, tenant_id, name, description, system_prompt, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (project_id, tenant_id, name, description, system_prompt, created_at),
            )
        return ProjectRecord(
            project_id=project_id,
            tenant_id=tenant_id,
            name=name,
            description=description,
            system_prompt=system_prompt,
            created_at=created_at,
        )

    def list_projects(self, tenant_id: str) -> list[ProjectRecord]:
        """List all projects belonging to a tenant, newest first."""
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT project_id, tenant_id, name, description, system_prompt, created_at
                FROM projects
                WHERE tenant_id = ?
                ORDER BY rowid DESC
                """,
                (tenant_id,),
            ).fetchall()
        return [
            ProjectRecord(
                project_id=r["project_id"],
                tenant_id=r["tenant_id"],
                name=r["name"],
                description=r["description"],
                system_prompt=r["system_prompt"],
                created_at=r["created_at"],
            )
            for r in rows
        ]

    def get_project(self, tenant_id: str, project_id: str) -> ProjectRecord | None:
        """Retrieve a single project scoped to a tenant."""
        with self._lock:
            r = self._conn.execute(
                """
                SELECT project_id, tenant_id, name, description, system_prompt, created_at
                FROM projects
                WHERE project_id = ? AND tenant_id = ?
                """,
                (project_id, tenant_id),
            ).fetchone()
        if r is None:
            return None
        return ProjectRecord(
            project_id=r["project_id"],
            tenant_id=r["tenant_id"],
            name=r["name"],
            description=r["description"],
            system_prompt=r["system_prompt"],
            created_at=r["created_at"],
        )

    def update_project(
        self,
        tenant_id: str,
        project_id: str,
        *,
        name: str,
        description: str = "",
        system_prompt: str = "",
    ) -> ProjectRecord | None:
        """Update name, description, and system instructions of an existing tenant project."""
        with self._lock, self._conn:
            cursor = self._conn.execute(
                """
                UPDATE projects
                SET name = ?, description = ?, system_prompt = ?
                WHERE project_id = ? AND tenant_id = ?
                """,
                (name, description, system_prompt, project_id, tenant_id),
            )
        if cursor.rowcount == 0:
            return None
        return self.get_project(tenant_id, project_id)

    def delete_project(self, tenant_id: str, project_id: str) -> bool:
        """Delete a project and detach its conversations (preserving chat history)."""
        with self._lock, self._conn:
            self._conn.execute(
                "UPDATE conversations SET project_id = NULL WHERE project_id = ? AND tenant_id = ?",
                (project_id, tenant_id),
            )
            cursor = self._conn.execute(
                "DELETE FROM projects WHERE project_id = ? AND tenant_id = ?",
                (project_id, tenant_id),
            )
        return cursor.rowcount > 0

    def create_conversation(
        self,
        *,
        tenant_id: str,
        title: str = "New Chat",
        project_id: str | None = None,
    ) -> ConversationRecord:
        """Create a new persistent conversation."""
        conversation_id = f"conv_{uuid4().hex[:12]}"
        now = datetime.now(UTC).isoformat()
        with self._lock, self._conn:
            self._conn.execute(
                """
                INSERT INTO conversations (
                    conversation_id, tenant_id, project_id, title, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (conversation_id, tenant_id, project_id, title, now, now),
            )
        return ConversationRecord(
            conversation_id=conversation_id,
            tenant_id=tenant_id,
            project_id=project_id,
            title=title,
            created_at=now,
            updated_at=now,
        )

    def list_conversations(
        self,
        tenant_id: str,
        *,
        project_id: str | None = None,
        limit: int = 50,
    ) -> list[ConversationRecord]:
        """List conversations for a tenant (pinned first, then newest updated)."""
        with self._lock:
            if project_id is not None:
                rows = self._conn.execute(
                    """
                    SELECT conversation_id, tenant_id, project_id, title,
                           is_pinned, created_at, updated_at
                    FROM conversations
                    WHERE tenant_id = ? AND project_id = ?
                    ORDER BY is_pinned DESC, updated_at DESC, rowid DESC
                    LIMIT ?
                    """,
                    (tenant_id, project_id, limit),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    """
                    SELECT conversation_id, tenant_id, project_id, title,
                           is_pinned, created_at, updated_at
                    FROM conversations
                    WHERE tenant_id = ?
                    ORDER BY is_pinned DESC, updated_at DESC, rowid DESC
                    LIMIT ?
                    """,
                    (tenant_id, limit),
                ).fetchall()
        return [
            ConversationRecord(
                conversation_id=r["conversation_id"],
                tenant_id=r["tenant_id"],
                project_id=r["project_id"],
                title=r["title"],
                is_pinned=bool(r["is_pinned"]),
                created_at=r["created_at"],
                updated_at=r["updated_at"],
            )
            for r in rows
        ]

    def get_conversation(self, tenant_id: str, conversation_id: str) -> ConversationRecord | None:
        """Retrieve a single conversation scoped to a tenant."""
        with self._lock:
            r = self._conn.execute(
                """
                SELECT conversation_id, tenant_id, project_id, title,
                       is_pinned, created_at, updated_at
                FROM conversations
                WHERE conversation_id = ? AND tenant_id = ?
                """,
                (conversation_id, tenant_id),
            ).fetchone()
        if r is None:
            return None
        return ConversationRecord(
            conversation_id=r["conversation_id"],
            tenant_id=r["tenant_id"],
            project_id=r["project_id"],
            title=r["title"],
            is_pinned=bool(r["is_pinned"]),
            created_at=r["created_at"],
            updated_at=r["updated_at"],
        )

    def delete_conversation(self, tenant_id: str, conversation_id: str) -> bool:
        """Delete a tenant's conversation and all of its messages."""
        with self._lock, self._conn:
            cursor = self._conn.execute(
                "DELETE FROM conversations WHERE conversation_id = ? AND tenant_id = ?",
                (conversation_id, tenant_id),
            )
            if cursor.rowcount > 0:
                self._conn.execute(
                    "DELETE FROM chat_attachments WHERE conversation_id = ?",
                    (conversation_id,),
                )
                self._conn.execute(
                    "DELETE FROM chat_messages WHERE conversation_id = ?",
                    (conversation_id,),
                )
        return cursor.rowcount > 0

    def update_conversation(
        self,
        tenant_id: str,
        conversation_id: str,
        *,
        title: str | None = None,
        is_pinned: bool | None = None,
    ) -> ConversationRecord | None:
        """Update a tenant conversation's title and/or pin status."""
        existing = self.get_conversation(tenant_id, conversation_id)
        if existing is None:
            return None
        next_title = title if title is not None else existing.title
        next_pinned = int(is_pinned) if is_pinned is not None else int(existing.is_pinned)
        next_updated = datetime.now(UTC).isoformat() if title is not None else existing.updated_at
        with self._lock, self._conn:
            self._conn.execute(
                """
                UPDATE conversations
                SET title = ?, is_pinned = ?, updated_at = ?
                WHERE conversation_id = ? AND tenant_id = ?
                """,
                (next_title, next_pinned, next_updated, conversation_id, tenant_id),
            )
        return self.get_conversation(tenant_id, conversation_id)

    def rename_conversation(
        self,
        tenant_id: str,
        conversation_id: str,
        title: str,
    ) -> ConversationRecord | None:
        """Rename a tenant's conversation and update its timestamp."""
        return self.update_conversation(tenant_id, conversation_id, title=title)

    def search_conversations(
        self,
        tenant_id: str,
        query: str,
        *,
        project_id: str | None = None,
        limit: int = 50,
    ) -> list[ConversationRecord]:
        """Search conversations by title or message content (case-insensitive)."""
        pattern = f"%{query.strip()}%"
        with self._lock:
            if project_id is not None:
                rows = self._conn.execute(
                    """
                    SELECT DISTINCT c.conversation_id, c.tenant_id, c.project_id,
                                    c.title, c.is_pinned, c.created_at, c.updated_at
                    FROM conversations c
                    LEFT JOIN chat_messages m ON m.conversation_id = c.conversation_id
                    WHERE c.tenant_id = ? AND c.project_id = ?
                      AND (c.title LIKE ? OR m.content LIKE ?)
                    ORDER BY c.is_pinned DESC, c.updated_at DESC
                    LIMIT ?
                    """,
                    (tenant_id, project_id, pattern, pattern, limit),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    """
                    SELECT DISTINCT c.conversation_id, c.tenant_id, c.project_id,
                                    c.title, c.is_pinned, c.created_at, c.updated_at
                    FROM conversations c
                    LEFT JOIN chat_messages m ON m.conversation_id = c.conversation_id
                    WHERE c.tenant_id = ?
                      AND (c.title LIKE ? OR m.content LIKE ?)
                    ORDER BY c.is_pinned DESC, c.updated_at DESC
                    LIMIT ?
                    """,
                    (tenant_id, pattern, pattern, limit),
                ).fetchall()
        return [
            ConversationRecord(
                conversation_id=r["conversation_id"],
                tenant_id=r["tenant_id"],
                project_id=r["project_id"],
                title=r["title"],
                is_pinned=bool(r["is_pinned"]),
                created_at=r["created_at"],
                updated_at=r["updated_at"],
            )
            for r in rows
        ]

    def delete_last_turn(self, tenant_id: str, conversation_id: str) -> bool:
        """Remove last user turn (and trailing assistant reply) for edit-and-resubmit."""
        if self.get_conversation(tenant_id, conversation_id) is None:
            return False
        with self._lock, self._conn:
            rows = self._conn.execute(
                """
                SELECT id, role FROM chat_messages
                WHERE conversation_id = ?
                ORDER BY id DESC
                LIMIT 2
                """,
                (conversation_id,),
            ).fetchall()
            if not rows:
                return False
            ids_to_delete: list[int] = []
            if rows[0]["role"] == "assistant":
                ids_to_delete.append(int(rows[0]["id"]))
                if len(rows) > 1 and rows[1]["role"] == "user":
                    ids_to_delete.append(int(rows[1]["id"]))
            elif rows[0]["role"] == "user":
                ids_to_delete.append(int(rows[0]["id"]))
            if not ids_to_delete:
                return False
            placeholders = ",".join("?" for _ in ids_to_delete)
            self._conn.execute(
                f"DELETE FROM chat_attachments WHERE message_id IN ({placeholders})",  # noqa: S608
                ids_to_delete,
            )
            self._conn.execute(
                f"DELETE FROM chat_messages WHERE id IN ({placeholders})",  # noqa: S608
                ids_to_delete,
            )
        return True

    def delete_last_assistant_message(self, tenant_id: str, conversation_id: str) -> bool:
        """Delete the latest assistant message in a conversation (for regenerate)."""
        if self.get_conversation(tenant_id, conversation_id) is None:
            return False
        with self._lock, self._conn:
            row = self._conn.execute(
                """
                SELECT id, role FROM chat_messages
                WHERE conversation_id = ?
                ORDER BY id DESC
                LIMIT 1
                """,
                (conversation_id,),
            ).fetchone()
            if row is None or row["role"] != "assistant":
                return False
            self._conn.execute("DELETE FROM chat_messages WHERE id = ?", (int(row["id"]),))
        return True

    def delete_all_conversations(self, tenant_id: str, project_id: str | None = None) -> int:
        """Delete all conversations (and their messages) for a tenant or specific project."""
        with self._lock, self._conn:
            if project_id is not None:
                rows = self._conn.execute(
                    """
                    SELECT conversation_id FROM conversations
                    WHERE tenant_id = ? AND project_id = ?
                    """,
                    (tenant_id, project_id),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    "SELECT conversation_id FROM conversations WHERE tenant_id = ?",
                    (tenant_id,),
                ).fetchall()

            conv_ids = [r["conversation_id"] for r in rows]
            if not conv_ids:
                return 0

            placeholders = ",".join("?" for _ in conv_ids)
            self._conn.execute(
                f"DELETE FROM chat_attachments WHERE conversation_id IN ({placeholders})",  # noqa: S608
                conv_ids,
            )
            self._conn.execute(
                f"DELETE FROM chat_messages WHERE conversation_id IN ({placeholders})",  # noqa: S608
                conv_ids,
            )
            sql = (
                "DELETE FROM conversations WHERE tenant_id = ? "
                f"AND conversation_id IN ({placeholders})"
            )
            cursor = self._conn.execute(sql, [tenant_id, *conv_ids])
        return int(cursor.rowcount)

    def add_chat_message(
        self,
        *,
        tenant_id: str,
        conversation_id: str,
        role: str,
        content: str,
        models: str = "",
        task_category: str = "",
        execution_mode: str = "",
        cost_usd: float = 0.0,
        latency_ms: float = 0.0,
        attachments: list[dict[str, object]] | None = None,
        candidates: list[dict[str, object]] | None = None,
    ) -> ChatMessageRecord:
        """Append a message (and optional attachments/candidates) to a conversation."""
        now = datetime.now(UTC).isoformat()
        stored_attachments: list[dict[str, object]] = []
        stored_candidates = list(candidates or [])
        candidates_serialized = json.dumps(stored_candidates)
        with self._lock, self._conn:
            cursor = self._conn.execute(
                """
                INSERT INTO chat_messages (
                    conversation_id, role, content, models,
                    task_category, execution_mode, cost_usd, latency_ms,
                    candidates_json, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    conversation_id,
                    role,
                    content,
                    models,
                    task_category,
                    execution_mode,
                    cost_usd,
                    latency_ms,
                    candidates_serialized,
                    now,
                ),
            )
            msg_id = int(cursor.lastrowid or 0)
            for att in attachments or []:
                att_entry = {
                    "name": str(att.get("name", "file")),
                    "mime_type": str(att.get("mime_type", "application/octet-stream")),
                    "kind": str(att.get("kind", "document")),
                    "data_base64": att.get("data_base64"),
                    "text_content": att.get("text_content"),
                }
                self._conn.execute(
                    """
                    INSERT INTO chat_attachments (
                        message_id, conversation_id, name, mime_type,
                        kind, data_base64, text_content
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        msg_id,
                        conversation_id,
                        att_entry["name"],
                        att_entry["mime_type"],
                        att_entry["kind"],
                        att_entry["data_base64"],
                        att_entry["text_content"],
                    ),
                )
                stored_attachments.append(att_entry)
            if role == "user":
                auto_title = content.strip().replace("\n", " ")[:56]
                self._conn.execute(
                    """
                    UPDATE conversations
                    SET title = CASE
                            WHEN title IN ('New Chat', 'Yeni Sohbet') THEN ?
                            ELSE title
                        END,
                        updated_at = ?
                    WHERE conversation_id = ? AND tenant_id = ?
                    """,
                    (auto_title, now, conversation_id, tenant_id),
                )
            else:
                self._conn.execute(
                    """
                    UPDATE conversations
                    SET updated_at = ?
                    WHERE conversation_id = ? AND tenant_id = ?
                    """,
                    (now, conversation_id, tenant_id),
                )
        return ChatMessageRecord(
            id=msg_id,
            conversation_id=conversation_id,
            role=role,
            content=content,
            models=models,
            task_category=task_category,
            execution_mode=execution_mode,
            cost_usd=cost_usd,
            latency_ms=latency_ms,
            created_at=now,
            attachments=stored_attachments,
            candidates=stored_candidates,
        )

    def get_chat_messages(self, tenant_id: str, conversation_id: str) -> list[ChatMessageRecord]:
        """Return ordered messages (with attachments) for a tenant's conversation."""
        if self.get_conversation(tenant_id, conversation_id) is None:
            return []
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT id, conversation_id, role, content, models,
                       task_category, execution_mode, cost_usd, latency_ms,
                       candidates_json, created_at
                FROM chat_messages
                WHERE conversation_id = ?
                ORDER BY id ASC
                """,
                (conversation_id,),
            ).fetchall()
            att_rows = self._conn.execute(
                """
                SELECT message_id, name, mime_type, kind, data_base64, text_content
                FROM chat_attachments
                WHERE conversation_id = ?
                ORDER BY id ASC
                """,
                (conversation_id,),
            ).fetchall()

        atts_by_msg: dict[int, list[dict[str, object]]] = {}
        for ar in att_rows:
            atts_by_msg.setdefault(int(ar["message_id"]), []).append(
                {
                    "name": ar["name"],
                    "mime_type": ar["mime_type"],
                    "kind": ar["kind"],
                    "data_base64": ar["data_base64"],
                    "text_content": ar["text_content"],
                }
            )

        return [
            ChatMessageRecord(
                id=int(r["id"]),
                conversation_id=r["conversation_id"],
                role=r["role"],
                content=r["content"],
                models=r["models"],
                task_category=r["task_category"],
                execution_mode=r["execution_mode"],
                cost_usd=float(r["cost_usd"]),
                latency_ms=float(r["latency_ms"]),
                created_at=r["created_at"],
                attachments=atts_by_msg.get(int(r["id"]), []),
                candidates=json.loads(r["candidates_json"] or "[]"),
            )
            for r in rows
        ]

    def close(self) -> None:
        """Close the underlying SQLite connection."""
        self._conn.close()
