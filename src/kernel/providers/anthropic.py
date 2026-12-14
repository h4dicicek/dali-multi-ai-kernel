"""Anthropic Messages API async HTTP provider."""

from __future__ import annotations

import json
import time
from collections.abc import AsyncIterator
from typing import Any

import httpx

from kernel.providers.base import (
    BaseProvider,
    ProviderError,
    ProviderRateLimitError,
    ProviderResult,
    ProviderTimeoutError,
    ProviderUnavailableError,
)
from kernel.types import KernelRequest, Role, UsageMetrics


class AnthropicProvider(BaseProvider):
    """Adapter for Anthropic's /v1/messages endpoint."""

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str = "https://api.anthropic.com",
        api_version: str = "2023-06-01",
        timeout_seconds: float = 30.0,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.api_version = api_version
        self.timeout_seconds = timeout_seconds
        self._external_client = client

    @property
    def name(self) -> str:
        return "anthropic"

    def _build_payload(self, request: KernelRequest, model: str) -> dict[str, Any]:
        system_parts: list[str] = []
        messages: list[dict[str, Any]] = []
        for msg in request.messages:
            if msg.role == Role.SYSTEM:
                system_parts.append(msg.content)
                continue

            if not msg.attachments:
                messages.append({"role": msg.role.value, "content": msg.content})
                continue

            blocks: list[dict[str, Any]] = []
            text_parts = [msg.content]
            for att in msg.attachments:
                if att.kind == "image" and att.data_base64:
                    blocks.append(
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": att.mime_type,
                                "data": att.data_base64,
                            },
                        }
                    )
                elif att.mime_type == "application/pdf" and att.data_base64:
                    blocks.append(
                        {
                            "type": "document",
                            "source": {
                                "type": "base64",
                                "media_type": "application/pdf",
                                "data": att.data_base64,
                            },
                        }
                    )
                elif att.text_content:
                    text_parts.append(
                        f'<attached_file name="{att.name}" mime="{att.mime_type}">\n'
                        f"{att.text_content}\n</attached_file>"
                    )
            blocks.append({"type": "text", "text": "\n\n".join(text_parts)})
            messages.append({"role": msg.role.value, "content": blocks})

        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "max_tokens": request.max_tokens or 1024,
            "temperature": request.temperature,
        }
        if system_parts:
            payload["system"] = "\n".join(system_parts)
        return payload

    def _raise_for_status(self, response: httpx.Response) -> None:
        if response.status_code < 400:
            return
        if response.status_code == 429:
            raise ProviderRateLimitError(self.name, f"HTTP 429: {response.text[:200]}")
        if response.status_code >= 500:
            raise ProviderUnavailableError(
                self.name, f"HTTP {response.status_code}: {response.text[:200]}"
            )
        raise ProviderError(
            self.name,
            f"HTTP {response.status_code}: {response.text[:200]}",
            retryable=False,
        )

    async def generate(self, request: KernelRequest, model: str) -> ProviderResult:
        url = f"{self.base_url}/v1/messages"
        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": self.api_version,
        }
        payload = self._build_payload(request, model)
        start = time.perf_counter()

        try:
            if self._external_client is not None:
                response = await self._external_client.post(
                    url, headers=headers, json=payload, timeout=self.timeout_seconds
                )
            else:
                async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                    response = await client.post(url, headers=headers, json=payload)
        except httpx.TimeoutException as exc:
            raise ProviderTimeoutError(self.name, str(exc)) from exc
        except httpx.HTTPError as exc:
            raise ProviderUnavailableError(self.name, str(exc)) from exc

        self._raise_for_status(response)
        data = response.json()
        latency_ms = round((time.perf_counter() - start) * 1000.0, 2)

        text_blocks = [b["text"] for b in data.get("content", []) if b.get("type") == "text"]
        content = "\n".join(text_blocks)
        raw_usage = data.get("usage", {})
        usage = UsageMetrics(
            input_tokens=int(raw_usage.get("input_tokens", 0)),
            output_tokens=int(raw_usage.get("output_tokens", 0)),
            latency_ms=latency_ms,
        )
        return ProviderResult(provider=self.name, model=model, content=content, usage=usage)

    async def generate_stream(
        self,
        request: KernelRequest,
        model: str,
    ) -> AsyncIterator[str | ProviderResult]:
        """Stream real token deltas from Anthropic's /v1/messages SSE stream."""
        url = f"{self.base_url}/v1/messages"
        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": self.api_version,
        }
        payload = self._build_payload(request, model)
        payload["stream"] = True
        start = time.perf_counter()
        chunks: list[str] = []
        input_tokens = 0
        output_tokens = 0

        async def _consume(client: httpx.AsyncClient) -> AsyncIterator[str]:
            nonlocal input_tokens, output_tokens
            async with client.stream(
                "POST", url, headers=headers, json=payload, timeout=self.timeout_seconds
            ) as response:
                if response.status_code >= 400:
                    await response.aread()
                    self._raise_for_status(response)
                async for raw_line in response.aiter_lines():
                    line = raw_line.strip()
                    if not line.startswith("data:"):
                        continue
                    data_str = line[5:].strip()
                    if not data_str:
                        continue
                    try:
                        evt = json.loads(data_str)
                    except json.JSONDecodeError:
                        continue
                    evt_type = evt.get("type")
                    if evt_type == "message_start":
                        usage_obj = (evt.get("message") or {}).get("usage") or {}
                        input_tokens = int(usage_obj.get("input_tokens", input_tokens) or 0)
                    elif evt_type == "message_delta":
                        usage_obj = evt.get("usage") or {}
                        output_tokens = int(usage_obj.get("output_tokens", output_tokens) or 0)
                    elif evt_type == "content_block_delta":
                        delta = evt.get("delta") or {}
                        if delta.get("type") == "text_delta" and delta.get("text"):
                            piece = str(delta["text"])
                            chunks.append(piece)
                            yield piece

        try:
            if self._external_client is not None:
                async for piece in _consume(self._external_client):
                    yield piece
            else:
                async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                    async for piece in _consume(client):
                        yield piece
        except httpx.TimeoutException as exc:
            raise ProviderTimeoutError(self.name, str(exc)) from exc
        except httpx.HTTPError as exc:
            raise ProviderUnavailableError(self.name, str(exc)) from exc

        latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
        full_text = "".join(chunks)
        if output_tokens == 0 and full_text:
            output_tokens = max(1, len(full_text) // 4)
        usage = UsageMetrics(
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=latency_ms,
        )
        yield ProviderResult(provider=self.name, model=model, content=full_text, usage=usage)
