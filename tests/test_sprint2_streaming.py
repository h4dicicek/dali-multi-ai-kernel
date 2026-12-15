"""Tests for Sprint 2: real token streaming, fallback streaming, and upgraded UI."""

from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path

import pytest

from kernel.orchestrator import AIKernel
from kernel.providers import BaseProvider, ProviderResult, ProviderUnavailableError
from kernel.registry import ModelProfile, ModelRegistry
from kernel.types import KernelRequest, KernelResponse, Message, Role, TaskCategory, UsageMetrics


class _StreamingProvider(BaseProvider):
    def __init__(self, name: str, chunks: list[str], fail_before_emit: bool = False) -> None:
        self._name = name
        self._chunks = chunks
        self._fail_before_emit = fail_before_emit

    @property
    def name(self) -> str:
        return self._name

    async def generate(self, request: KernelRequest, model: str) -> ProviderResult:
        if self._fail_before_emit:
            raise ProviderUnavailableError(self._name, "down")
        text = "".join(self._chunks)
        return ProviderResult(
            provider=self._name,
            model=model,
            content=text,
            usage=UsageMetrics(input_tokens=5, output_tokens=10, latency_ms=1.0),
        )

    async def generate_stream(
        self,
        request: KernelRequest,
        model: str,
    ) -> AsyncIterator[str | ProviderResult]:
        if self._fail_before_emit:
            raise ProviderUnavailableError(self._name, "down")
        for chunk in self._chunks:
            yield chunk
        yield ProviderResult(
            provider=self._name,
            model=model,
            content="".join(self._chunks),
            usage=UsageMetrics(input_tokens=5, output_tokens=10, latency_ms=1.0),
        )


@pytest.mark.asyncio
async def test_kernel_execute_stream_yields_incremental_chunks_and_falls_back() -> None:
    registry = ModelRegistry(
        models=[
            ModelProfile(
                model_id="primary/m1",
                provider="primary",
                model_name="m1",
                capabilities={TaskCategory.GENERAL: 0.99},
            ),
            ModelProfile(
                model_id="backup/m2",
                provider="backup",
                model_name="m2",
                capabilities={TaskCategory.GENERAL: 0.8},
            ),
        ]
    )
    kernel = AIKernel(
        providers={
            "primary": _StreamingProvider("primary", [], fail_before_emit=True),
            "backup": _StreamingProvider("backup", ["Merhaba ", "Dali ", "Kernel!"]),
        },
        registry=registry,
    )

    deltas: list[str] = []
    final_response: KernelResponse | None = None
    async for item in kernel.execute_stream(
        KernelRequest(messages=[Message(role=Role.USER, content="Hi")])
    ):
        if isinstance(item, str):
            deltas.append(item)
        else:
            final_response = item

    assert deltas == ["Merhaba ", "Dali ", "Kernel!"]
    assert final_response is not None
    assert final_response.content == "Merhaba Dali Kernel!"
    assert final_response.decision.fallback_used is True
    assert final_response.contributing_models == ["backup/m2"]


def test_ui_includes_stop_button_syntax_highlighting_and_rich_markdown() -> None:
    static_dir = Path(__file__).resolve().parents[1] / "src" / "api" / "static"
    html = (static_dir / "index.html").read_text(encoding="utf-8")
    app_js = (static_dir / "app.js").read_text(encoding="utf-8")
    assert 'id="stopBtn"' in html
    assert "new AbortController()" in app_js
    assert "function highlightCode(" in app_js
    assert "md-table" in app_js
    assert "<blockquote>" in app_js
    assert "<ol>" in app_js
