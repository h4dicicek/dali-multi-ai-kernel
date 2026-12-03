# ADR-001: Kernel-First and Provider-Agnostic Architecture

- **Date:** 2026-12-03
- **Status:** Accepted

## Context

This project is a multi-AI orchestration platform starting with a small group of early users and evolving into a SaaS product. Its core value is not simple API proxying, but intelligent task analysis, model selection, multi-provider response synthesis, and resilient fallback handling.

## Decision

1. **Kernel-First Design:** All core orchestration logic (`src/kernel/`) will be completely decoupled from the web framework (FastAPI). The API layer (`src/api/`) will act strictly as a thin HTTP adapter around the kernel.
2. **Unified Provider Contract:** Every AI provider will implement a common async interface (`BaseProvider`). Adding a new provider will require only registering a new adapter, without touching routing or synthesis internals.
3. **Telemetry from Day One:** To enable future SaaS billing, quotas, and analytics without refactoring, every kernel response will include token usage, estimated cost, latency, and routing decision metadata.
4. **Tech Stack:** Python 3.11+ (3.13 locally), FastAPI, Pydantic v2, `httpx` (async HTTP), `pytest`, and `ruff`.

## Consequences

- **Pros:** Core logic can be tested rapidly without starting an HTTP server; the same kernel can later power a CLI, background workers, or gRPC endpoints.
- **Trade-offs:** Strict boundaries must be maintained between kernel data contracts (`types.py`) and HTTP schemas (`schemas.py`); FastAPI imports must never leak into `src/kernel/`.
