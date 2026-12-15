"""Automatic local model discovery for Ollama (/api/tags)."""

from __future__ import annotations

import httpx

from kernel.registry import ModelProfile, ModelRegistry
from kernel.types import TaskCategory


def ollama_root_url(ollama_base_url: str) -> str:
    """Normalize an OpenAI-compatible Ollama base_url (e.g. .../v1) to its native root."""
    cleaned = ollama_base_url.strip().rstrip("/")
    if cleaned.endswith("/v1"):
        cleaned = cleaned[:-3].rstrip("/")
    return cleaned


def infer_ollama_profile(model_name: str) -> ModelProfile:
    """Build a sensible zero-cost ModelProfile for a locally installed Ollama model tag."""
    lower = model_name.lower()
    is_vision = any(
        k in lower
        for k in ("llava", "vision", "-vl", "minicpm-v", "moondream", "pixtral", "gemma3")
    )
    is_coder = any(
        k in lower
        for k in ("coder", "codellama", "starcoder", "codegemma", "codestral", "qwen2.5-coder")
    )
    is_reasoner = any(k in lower for k in ("-r1", ":r1", "deepseek-r1", "qwq", "reason", "think"))

    caps = {
        TaskCategory.CODING: 0.87 if is_coder else (0.83 if is_reasoner else 0.78),
        TaskCategory.REASONING: 0.88 if is_reasoner else (0.81 if is_coder else 0.78),
        TaskCategory.ANALYSIS: 0.84 if is_reasoner else 0.80,
        TaskCategory.CREATIVE: 0.78,
        TaskCategory.FAST_QA: 0.86 if not is_reasoner else 0.76,
        TaskCategory.MATH: 0.88 if is_reasoner else (0.82 if is_coder else 0.76),
        TaskCategory.GENERAL: 0.82,
    }
    return ModelProfile(
        model_id=f"ollama/{model_name}",
        provider="ollama",
        model_name=model_name,
        capabilities=caps,
        cost_per_1k_input=0.0,
        cost_per_1k_output=0.0,
        speed_score=0.85,
        context_window=32_768,
        supports_vision=is_vision,
        supports_pdf=False,
    )


async def discover_ollama_models(
    ollama_base_url: str,
    registry: ModelRegistry,
    *,
    client: httpx.AsyncClient | None = None,
    timeout_seconds: float = 2.5,
) -> list[str]:
    """Query Ollama's /api/tags and register any local models not yet in the registry."""
    if not ollama_base_url or not ollama_base_url.strip():
        return []

    url = f"{ollama_root_url(ollama_base_url)}/api/tags"
    try:
        if client is not None:
            resp = await client.get(url, timeout=timeout_seconds)
        else:
            async with httpx.AsyncClient(timeout=timeout_seconds) as temp_client:
                resp = await temp_client.get(url)
        if resp.status_code != 200:
            return []
        payload = resp.json()
    except Exception:
        return []

    newly_registered: list[str] = []
    for entry in payload.get("models", []) if isinstance(payload, dict) else []:
        if not isinstance(entry, dict):
            continue
        raw_name = str(entry.get("name") or "").strip()
        if not raw_name:
            continue
        model_id = f"ollama/{raw_name}"
        if registry.get(model_id) is None:
            registry.register(infer_ollama_profile(raw_name))
            newly_registered.append(model_id)

    return newly_registered
