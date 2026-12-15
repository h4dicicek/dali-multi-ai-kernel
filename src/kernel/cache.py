"""Bounded in-memory TTL response cache for repeated identical kernel requests."""

from __future__ import annotations

import hashlib
import json
import time

from kernel.types import KernelRequest, KernelResponse


class TTLResponseCache:
    def __init__(self, ttl_seconds: float = 300.0, max_size: int = 256) -> None:
        """Initialize the TTLResponseCache with a time-to-live and maximum size."""
        self.ttl_seconds = ttl_seconds
        self.max_size = max_size
        self._entries: dict[
            str, tuple[KernelResponse, float]
        ] = {}  # cache_key -> (cached_response, expires_at_monotonic)

    @staticmethod
    def make_key(request: KernelRequest) -> str:
        """Generate a deterministic, tenant-isolated cache key for a KernelRequest."""
        serialized_messages = []
        for m in request.messages:
            msg_entry: dict[str, object] = {"role": m.role.value, "content": m.content}
            if m.attachments:
                msg_entry["attachments"] = [
                    {
                        "name": a.name,
                        "mime_type": a.mime_type,
                        "kind": a.kind,
                        "digest": hashlib.sha256(
                            (a.data_base64 or a.text_content or "").encode("utf-8")
                        ).hexdigest(),
                    }
                    for a in m.attachments
                ]
            serialized_messages.append(msg_entry)

        payload = {
            "tenant_id": request.tenant_id or "anonymous",
            "strategy": request.strategy.value,
            "preferred_model": request.preferred_model,
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
            "messages": serialized_messages,
        }
        serialized = json.dumps(payload, sort_keys=True)
        return hashlib.sha256(serialized.encode("utf-8")).hexdigest()

    def get(self, key: str) -> KernelResponse | None:
        """Retrieve a cached KernelResponse if it exists and is not expired."""
        entry = self._entries.get(key)
        if entry is None:
            return None
        response, expires_at = entry
        if time.monotonic() >= expires_at:
            self._entries.pop(key, None)
            return None
        return response.model_copy(deep=True)

    def set(self, key: str, response: KernelResponse) -> None:
        """Store a KernelResponse in the cache with the current TTL."""
        if key not in self._entries and len(self._entries) >= self.max_size:
            oldest_key = next(iter(self._entries))
            self._entries.pop(oldest_key, None)
        self._entries[key] = (response.model_copy(deep=True), time.monotonic() + self.ttl_seconds)

    def clear(self) -> None:
        self._entries.clear()
