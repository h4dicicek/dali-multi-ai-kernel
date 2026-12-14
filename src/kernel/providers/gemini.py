"""Google Gemini REST API async HTTP provider."""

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


class GeminiProvider(BaseProvider):
    """Adapter for Google Gemini's generateContent REST endpoint."""

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str = "https://generativelanguage.googleapis.com",
        timeout_seconds: float = 30.0,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self._external_client = client

    @property
    def name(self) -> str:
        return "gemini"

    def _build_payload(self, request: KernelRequest) -> dict[str, Any]:
        system_parts: list[str] = []
        contents: list[dict[str, Any]] = []

        for msg in request.messages:
            if msg.role == Role.SYSTEM:
                system_parts.append(msg.content)
            else:
                gemini_role = "user" if msg.role == Role.USER else "model"
                parts: list[dict[str, Any]] = []
                text_parts = [msg.content]
                for att in msg.attachments:
                    if (
                        att.kind == "image" or att.mime_type == "application/pdf"
                    ) and att.data_base64:
                        parts.append(
                            {
                                "inlineData": {
                                    "mimeType": att.mime_type,
                                    "data": att.data_base64,
                                }
                            }
                        )
                    elif att.text_content:
                        text_parts.append(
                            f'<attached_file name="{att.name}" mime="{att.mime_type}">\n'
                            f"{att.text_content}\n</attached_file>"
                        )
                parts.insert(0, {"text": "\n\n".join(text_parts)})
                contents.append({"role": gemini_role, "parts": parts})

        generation_config: dict[str, Any] = {"temperature": request.temperature}
        if request.max_tokens is not None:
            generation_config["maxOutputTokens"] = request.max_tokens

        payload: dict[str, Any] = {
            "contents": contents,
            "generationConfig": generation_config,
        }
        if system_parts:
            payload["systemInstruction"] = {"parts": [{"text": "\n".join(system_parts)}]}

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
        url = f"{self.base_url}/v1beta/models/{model}:generateContent"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self.api_key,
        }
        payload = self._build_payload(request)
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
            raise ProviderTimeoutError(self.name, f"Request timed out: {exc}") from exc
        except httpx.HTTPError as exc:
            raise ProviderUnavailableError(self.name, f"HTTP error occurred: {exc}") from exc

        self._raise_for_status(response)
        data = response.json()
        latency_ms = round((time.perf_counter() - start) * 1000.0, 2)

        parts = data["candidates"][0]["content"]["parts"]
        content = "\n".join(p["text"] for p in parts if "text" in p)

        raw_usage = data.get("usageMetadata", {})
        input_tokens = int(raw_usage.get("promptTokenCount", 0))
        output_tokens = int(raw_usage.get("candidatesTokenCount", 0))

        return ProviderResult(
            provider=self.name,
            model=model,
            content=content,
            usage=UsageMetrics(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                latency_ms=latency_ms,
            ),
        )

    async def generate_stream(
        self,
        request: KernelRequest,
        model: str,
    ) -> AsyncIterator[str | ProviderResult]:
        """Stream real token deltas from Gemini's streamGenerateContent SSE endpoint."""
        url = f"{self.base_url}/v1beta/models/{model}:streamGenerateContent?alt=sse"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self.api_key,
        }
        payload = self._build_payload(request)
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
                    raw_usage = evt.get("usageMetadata") or {}
                    if raw_usage:
                        input_tokens = int(raw_usage.get("promptTokenCount", input_tokens) or 0)
                        output_tokens = int(
                            raw_usage.get("candidatesTokenCount", output_tokens) or 0
                        )
                    candidates = evt.get("candidates") or []
                    if candidates:
                        parts = (candidates[0].get("content") or {}).get("parts") or []
                        for part in parts:
                            text_piece = part.get("text")
                            if text_piece:
                                chunks.append(text_piece)
                                yield text_piece

        try:
            if self._external_client is not None:
                async for piece in _consume(self._external_client):
                    yield piece
            else:
                async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                    async for piece in _consume(client):
                        yield piece
        except httpx.TimeoutException as exc:
            raise ProviderTimeoutError(self.name, f"Request timed out: {exc}") from exc
        except httpx.HTTPError as exc:
            raise ProviderUnavailableError(self.name, f"HTTP error occurred: {exc}") from exc

        latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
        full_text = "".join(chunks)
        if output_tokens == 0 and full_text:
            output_tokens = max(1, len(full_text) // 4)
        yield ProviderResult(
            provider=self.name,
            model=model,
            content=full_text,
            usage=UsageMetrics(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                latency_ms=latency_ms,
            ),
        )
