"""Server-Sent Events (SSE) helpers for OpenAI-compatible streaming responses."""

from __future__ import annotations

import json
import time
from collections.abc import AsyncIterator

from kernel.types import KernelResponse


def format_sse_chunk(
    *,
    chunk_id: str,
    model: str,
    created: int,
    role: str | None = None,
    content: str | None = None,
    finish_reason: str | None = None,
) -> str:
    """Format a single OpenAI-compatible chat.completion.chunk SSE frame."""
    delta: dict[str, str] = {}
    if role is not None:
        delta["role"] = role
    if content is not None:
        delta["content"] = content

    payload = {
        "id": chunk_id,
        "object": "chat.completion.chunk",
        "created": created,
        "model": model,
        "choices": [
            {
                "index": 0,
                "delta": delta,
                "finish_reason": finish_reason,
            }
        ],
    }
    return f"data: {json.dumps(payload)}\n\n"


async def stream_kernel_response(
    result: KernelResponse,
    *,
    chunk_size: int = 24,
) -> AsyncIterator[str]:
    chunk_id = f"chatcmpl-{result.request_id}"
    model = ",".join(result.contributing_models)
    created = int(time.time())

    yield format_sse_chunk(chunk_id=chunk_id, model=model, created=created, role="assistant")
    for idx in range(0, len(result.content), chunk_size):
        piece = result.content[idx : idx + chunk_size]
        yield format_sse_chunk(chunk_id=chunk_id, model=model, created=created, content=piece)
        yield format_sse_chunk(
            chunk_id=chunk_id, model=model, created=created, finish_reason="stop"
        )
    yield "data: [DONE]\n\n"
