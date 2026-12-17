<p align="left">
  <img src="docs/assets/dali-logo.svg" alt="Dali Multi-AI Kernel Logo" width="72" />
</p>

# Dali Multi-AI Kernel

[![CI](https://github.com/h4dicicek/dali-multi-ai-kernel/actions/workflows/ci.yml/badge.svg)](https://github.com/h4dicicek/dali-multi-ai-kernel/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-zinc.svg)](LICENSE)

**Stop forcing users to pick which AI model to use.**

**Dali Multi-AI Kernel** is an open-source, kernel-first multi-AI orchestration engine, OpenAI-compatible API gateway, and sleek matte-black workspace UI. It analyzes every prompt in real time, automatically shifts gears between **single optimal routing**, **parallel multi-AI synthesis**, and **critic-refiner verification**, falls back seamlessly on provider outages, and keeps full control over cost, security, and local/cloud model freedom.

### Live Demo (30s)

https://github.com/user-attachments/assets/8500e2bd-f61e-4f00-ae78-5793f35f2a89

*Smart auto-routing (cloud + local Ollama), live streaming, sandboxed Mermaid preview, routing decision X-ray, system & provider diagnostics, and instant Dark/Light + EN/TR switching.*

---

## Why Dali Multi-AI Kernel?

- **Zero-Choice Auto-Orchestration (`AUTO`):** Simple questions route to the fastest model; complex coding/math shifts automatically into **Critic-Refiner** (Producer + independent Reviewer); complex architecture/analysis shifts into **Multi-AI Synthesis** (parallel providers merged into one refined answer).
- **Real Token Streaming, Adaptive Routing & Ollama Auto-Discovery:** Native provider-level SSE token streaming (`OpenAI`, `Anthropic`, `Gemini`, `OpenRouter`, `Groq`, `DeepSeek`, `Ollama`), **live EMA adaptive latency routing**, automatic local **Ollama `/api/tags` discovery**, vision/PDF-aware model routing (`supports_vision` / `supports_pdf`), explicit model pinning, and persistent SQLite attachment storage.
- **Fault Tolerance & Candidate Transparency:** Per-provider **Circuit Breaker** (ignoring non-retryable 4xx client errors), automatic cross-provider fallback, tenant-isolated **TTL Response Cache** (`0 ms` / `$0.00`), and **Candidate & Draft Comparison** exposing raw Producer/Critic/Synthesis drafts side by side.
- **Built-In Dual-Theme Workspace UI (`http://localhost:8000`):** **Dark & Light** workspace with **Projects** (create, edit, export `.json`/`.md`, import `.json`, share), **multimodal file/image upload** (click, drag-and-drop, `Ctrl+V` paste), **Right Side Live Preview Panel** (isolated sandboxed **HTML / SVG / Mermaid** iframe, source download, Routing Decision X-Ray + Candidate Comparison), **System & Provider Diagnostics Modal**, **rich Markdown** (tables, ordered lists, blockquotes, safe links, built-in syntax highlighting, KaTeX math), **Stop / Regenerate / Edit & Resubmit**, **conversation pinning** & `.md` export, chat search & rename, keyboard shortcuts (`Ctrl+K`, `Ctrl+/`, `Esc`), and **TR / EN** localization.
- **SaaS & Security Ready:** Strict **`Content-Security-Policy` (CSP)** (zero `'unsafe-inline'` scripts on main app), SHA-256 hashed `ak_live_...` API keys, bounded sliding-window rate limiting (`HTTP 429`), real USD cost metering & calendar-month budget caps (`HTTP 402`), 25 MB streaming body DoS limit (`HTTP 413`), strict attachment MIME allowlist, KaTeX SRI hashes, shared `httpx` connection pooling, and **80+ automated unit, streaming & security tests**.

---

## 30-Second Quickstart

### Option A: Local Python

#### Linux & macOS
```bash
git clone https://github.com/h4dicicek/dali-multi-ai-kernel.git
cd dali-multi-ai-kernel

python3 -m venv .venv
source .venv/bin/activate

pip install -e ".[dev]"
cp .env.example .env   # Optional: add provider keys, or run immediately with MockProvider
uvicorn api.app:app --reload
```
*(Debian/Ubuntu users may need `sudo apt install -y python3-venv` first.)*

#### Windows (PowerShell)
```powershell
git clone https://github.com/h4dicicek/dali-multi-ai-kernel.git
cd dali-multi-ai-kernel

python -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -e ".[dev]"
Copy-Item .env.example .env   # Optional: add provider keys, or run immediately with MockProvider
uvicorn api.app:app --reload
```

Open **`http://localhost:8000`** for the Web Workspace (or **`http://localhost:8000/docs`** for Swagger API docs in development mode).

### Option B: Docker Compose

```bash
cp .env.example .env
docker compose up --build
```

---

## Architecture

```text
dali-multi-ai-kernel/
├── models.json                     # External model capability & pricing catalog
├── Dockerfile / docker-compose.yml # Non-root Python 3.13 container + persistent ./data volume
├── render.yaml                     # One-click Render cloud deployment Blueprint
├── .github/workflows/ci.yml        # GitHub Actions CI (ruff check, ruff format, pytest)
├── src/
│   ├── config.py                   # Environment-driven settings (pydantic-settings)
│   ├── kernel/                     # 100% FastAPI-independent orchestration core
│   │   ├── types.py                # Core data contracts & input bounds
│   │   ├── cache.py                # Tenant-isolated bounded TTL response cache
│   │   ├── factory.py              # Settings -> AIKernel wiring
│   │   ├── providers/              # BaseProvider, OpenAICompatible, Anthropic, Gemini, Mock
│   │   ├── registry/               # ModelRegistry (JSON) + CircuitBreaker
│   │   ├── router/                 # TaskAnalyzer + category-aware SmartRouter
│   │   └── orchestrator/           # ResponseSynthesizer + AIKernel
│   ├── saas/                       # Thread-safe SQLite store (WAL) & sliding-window rate limiter
│   └── api/                        # Thin FastAPI gateway, SSE streaming, security middleware & UI
└── tests/                          # 70+ unit, API, SaaS, streaming, attachment & security tests
```

---

## API Overview

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Built-in matte-black Workspace UI (Projects, Chats, Live SSE, Usage, Admin) |
| `GET` | `/health` & `POST /v1/system/discover-ollama` | Circuit Breaker states, cache metrics & automatic local Ollama `/api/tags` discovery |
| `GET` | `/v1/models` | Registered models with vision/PDF capabilities & live EMA latency |
| `POST` | `/v1/orchestrate` | Smart routing / synthesis / critic with Routing Decision X-Ray & Candidate Drafts |
| `POST` | `/v1/chat/completions` | **OpenAI SDK-compatible** endpoint (`model: "auto"`, `"auto:synthesize"`, `"auto:critic"`, or pinned model ID, real `stream: true`) |
| `GET/POST/PATCH/DELETE` | `/v1/projects` | Tenant-scoped Projects (create, edit instructions, delete) |
| `GET` / `POST` | `/v1/projects/{id}/export` & `/v1/projects/import` | Export/import full projects (with conversations & messages) as JSON |
| `GET/POST/PATCH/DELETE` | `/v1/conversations` | Persistent conversations, search (`?q=`), rename, **pinning**, and bulk clear |
| `POST` | `/v1/conversations/{id}/messages/stream` | Real token SSE streaming with multimodal attachments & persisted records |
| `POST` | `/v1/conversations/{id}/regenerate` | Regenerate the latest assistant response with updated routing |
| `GET` | `/v1/usage` & `/v1/usage/history` | Aggregated cost/token summary & recent execution logs |
| `GET/POST/DELETE` | `/v1/admin/keys` | Admin API key issuance (`ak_live_...`), budget caps & revocation (`X-Admin-Key`) |

---

## Documentation & Community

- [01 — Requirements Specification](docs/01-requirements.md)
- [02 — Production Deployment Guide](docs/02-deployment.md)
- [03 — System Mastery Guide (TR)](docs/03-system-guide.md)
- [ADR-001 — Kernel-First Architecture](docs/adr/001-kernel-first-architecture.md)
- [Contributing Guide](CONTRIBUTING.md) · [Security Policy](SECURITY.md) · [MIT License](LICENSE)
