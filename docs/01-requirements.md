# 01 — Requirements Specification

> **Status:** Released (`v1.1.0+`)  
> **Vision:** **Dali Multi-AI Kernel** — an open-source, kernel-first multi-AI orchestration engine, OpenAI-compatible gateway, and dual-theme workspace UI.

---

## 1. Problem Statement

Users and developers working across multiple AI providers (OpenAI, Anthropic, Google Gemini, DeepSeek, Groq, OpenRouter, local Ollama) should not have to manually pick which model is best, fastest, or most cost-effective for every prompt. Relying on a single model creates vendor lock-in, single-point-of-failure outages, and weaker answers on complex coding, math, or architecture tasks.

**Solution:** A **kernel-first** orchestration engine exposed through a unified REST/SSE API and workspace UI that classifies tasks in real time, routes to optimal model(s) (including vision/PDF awareness), executes parallel **Multi-AI Synthesis** or **Critic-Refiner** verification on complex prompts, streams tokens live, and falls back seamlessly on provider errors.

---

## 2. Delivered Functional Capabilities (`v1.1.0+`)

### FR-1: Zero-Choice Smart Routing & Multimodal Awareness
- Deterministic zero-latency `TaskAnalyzer` (EN + TR signals) classifies prompts across 7 categories (`coding`, `math`, `reasoning`, `analysis`, `creative`, `fast_qa`, `general`) and estimates complexity (`0.0–1.0`).
- `SmartRouter` scores candidate models from external `models.json`, filters by `supports_vision` / `supports_pdf` when attachments are present, supports explicit model pinning, and shifts automatically between `single`, `synthesize`, and `critic` modes in `AUTO`.

### FR-2: Multi-Model Synthesis & Critic-Refiner
- **Multi-AI Synthesis (`synthesize`):** Executes distinct providers in parallel (`asyncio.gather`) and merges insights via a synthesizer prompt with XML untrusted-data fencing while preserving project instructions, recent history, and attachments.
- **Critic-Refiner (`critic`):** Producer generates an initial solution; an independent provider critiques and refines edge cases.

### FR-3: Fault Tolerance, Circuit Breaker & Caching
- Automatic cross-provider fallback across single, streaming, synthesis, and critic execution modes.
- Per-provider `CircuitBreaker` (`CLOSED -> OPEN -> HALF_OPEN`) tripping only on retryable upstream errors (`429`, `5xx`, timeouts), never on `4xx` client errors.
- Tenant-isolated `TTLResponseCache` (`0 ms` / `$0.00` on repeated deterministic requests, attachment-digest aware).

### FR-4: Native Async Providers & Real Token Streaming
- Pure `httpx` async adapters (with shared keep-alive connection pooling) for **OpenAI**, **Anthropic**, **Google Gemini**, **DeepSeek**, **Groq**, **OpenRouter**, **Ollama**, and zero-key **`MockProvider`**.
- Native SSE token streaming (`generate_stream` / `execute_stream`) for both `/v1/conversations/{id}/messages/stream` and `/v1/chat/completions` (`stream: true`).

### FR-5: Workspace UI & SaaS Gateway
- Built-in **Dark / Light** workspace UI with **Projects** (create, edit, export `.json`/`.md`, import `.json`, share), **persistent SQLite conversations** (search, rename, regenerate, stop, scoped clear-all), **multimodal uploads** (click, drag-and-drop, `Ctrl+V` paste), **Right Side Live Preview Panel** (sandboxed HTML/SVG `<iframe>`, source download, Routing Decision X-Ray), rich Markdown + built-in syntax highlighting + KaTeX math, and **TR / EN** localization.
- SaaS readiness: SHA-256 hashed `ak_live_...` keys, sliding-window rate limiting (`HTTP 429`), real USD cost metering, calendar-month budget caps (`HTTP 402`), and 25 MB streaming body DoS guard (`HTTP 413`).
