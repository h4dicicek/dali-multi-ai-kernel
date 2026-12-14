"""OpenAI-compatible async HTTP provider (OpenAI, DeepSeek, Groq, Ollama, vLLM)."""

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
from kernel.types import KernelRequest, UsageMetrics


class OpenAICompatibleProvider(BaseProvider):
    """Adapter for any provider exposing an OpenAI-compatible /chat/completions endpoint."""

    def __init__(
        self,
        *,
        name: str = "openai",
        api_key: str,
        base_url: str = "https://api.openai.com/v1",
        timeout_seconds: float = 30.0,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._name = name
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self._external_client = client

    @property
    def name(self) -> str:
        return self._name

    def _build_payload(self, request: KernelRequest, model: str) -> dict[str, Any]:
        formatted_messages: list[dict[str, Any]] = []
        for m in request.messages:
            if not m.attachments:
                formatted_messages.append({"role": m.role.value, "content": m.content})
                continue

            text_parts = [m.content]
            image_parts: list[dict[str, Any]] = []
            for att in m.attachments:
                if att.kind == "image" and att.data_base64:
                    image_parts.append(
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:{att.mime_type};base64,{att.data_base64}"},
                        }
                    )
                elif att.text_content:
                    text_parts.append(
                        f'<attached_file name="{att.name}" mime="{att.mime_type}">\n'
                        f"{att.text_content}\n</attached_file>"
                    )
                else:
                    text_parts.append(f"[Attached binary file: {att.name} ({att.mime_type})]")

            combined_text = "\n\n".join(text_parts)
            if image_parts:
                formatted_messages.append(
                    {
                        "role": m.role.value,
                        "content": [{"type": "text", "text": combined_text}, *image_parts],
                    }
                )
            else:
                formatted_messages.append({"role": m.role.value, "content": combined_text})

        payload: dict[str, Any] = {
            "model": model,
            "messages": formatted_messages,
            "temperature": request.temperature,
        }
        if request.max_tokens is not None:
            payload["max_tokens"] = request.max_tokens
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
        url = f"{self.base_url}/chat/completions"
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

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

        content = data["choices"][0]["message"]["content"]
        raw_usage = data.get("usage", {})
        usage = UsageMetrics(
            input_tokens=int(raw_usage.get("prompt_tokens", 0)),
            output_tokens=int(raw_usage.get("completion_tokens", 0)),
            latency_ms=latency_ms,
        )
        return ProviderResult(provider=self.name, model=model, content=content, usage=usage)

    async def generate_stream(
        self,
        request: KernelRequest,
        model: str,
    ) -> AsyncIterator[str | ProviderResult]:
        """Stream real token deltas from an OpenAI-compatible /chat/completions endpoint."""
        url = f"{self.base_url}/chat/completions"
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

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
                    if not data_str or data_str == "[DONE]":
                        continue
                    try:
                        evt = json.loads(data_str)
                    except json.JSONDecodeError:
                        continue
                    raw_usage = evt.get("usage")
                    if isinstance(raw_usage, dict):
                        input_tokens = int(raw_usage.get("prompt_tokens", input_tokens) or 0)
                        output_tokens = int(raw_usage.get("completion_tokens", output_tokens) or 0)
                    choices = evt.get("choices") or []
                    if choices:
                        delta = (choices[0].get("delta") or {}).get("content")
                        if delta:
                            chunks.append(delta)
                            yield delta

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
