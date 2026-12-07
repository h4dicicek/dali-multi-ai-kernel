# AI Combining Tool — Multi-AI Orchestration Kernel

A kernel-first multi-AI orchestration engine and unified FastAPI gateway that analyzes incoming requests, routes them to the most effective model(s), synthesizes responses from multiple providers in parallel when needed, and automatically falls back on provider failures.

## Core Capabilities (v0.1.0 MVP)

- **Smart Model Routing (`SmartRouter` + `TaskAnalyzer`):** Classifies prompts by task category (`coding`, `reasoning`, `analysis`, `math`, `creative`, `fast_qa`, `general`) and scores models using strategy weights (`auto`, `quality`, `fast`, `economy`, `synthesize`).
- **Multi-Model Parallel Synthesis (`ResponseSynthesizer`):** Executes top models from distinct providers in parallel (`asyncio.gather`) and synthesizes a unified answer with aggregated token/cost metering.
- **Fault Tolerance (`CircuitBreaker` + Fallback):** Automatically isolates failing providers and seamlessly falls back to the next healthy provider.
- **Multi-Provider Support:** Built-in async HTTP adapters for **OpenAI-compatible APIs** (OpenAI, DeepSeek, Groq, Ollama), **Anthropic**, **Google Gemini**, plus a zero-key **`MockProvider`** for local development and testing.
- **Unified API Layer:** Native `/v1/orchestrate` endpoint (with full routing decision transparency) and an **OpenAI-compatible** `/v1/chat/completions` endpoint supporting virtual models (`auto`, `auto:quality`, `auto:fast`, `auto:economy`, `auto:synthesize`).

---

## Architecture

```text
src/
├── config.py                    # Environment-driven settings (pydantic-settings)
├── kernel/
│   ├── types.py                 # Core data contracts (SaaS-ready request/usage/decision models)
│   ├── factory.py               # Settings -> AIKernel wiring (real or mock providers)
│   ├── providers/               # BaseProvider, OpenAICompatible, Anthropic, Gemini, Mock
│   ├── registry/                # ModelRegistry capability catalog + CircuitBreaker
│   ├── router/                  # TaskAnalyzer + multi-criteria SmartRouter
│   └── orchestrator/            # ResponseSynthesizer + AIKernel
└── api/
    ├── schemas.py               # HTTP schemas (native + OpenAI-compatible)
    ├── routes.py                # /health, /v1/models, /v1/orchestrate, /v1/chat/completions
    └── app.py                   # FastAPI application factory
```

---

## Quickstart (Local)

```bash
# 1. Create and activate virtual environment
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

# 2. Install package with dev tools
pip install -e ".[dev]"

# 3. (Optional) Configure real API keys
cp .env.example .env
# Without keys, the kernel automatically runs with MockProvider for safe local testing.

# 4. Run tests and linter
ruff check .
pytest

# 5. Start the API server
uvicorn api.app:app --reload
```

Open interactive Swagger docs at **http://localhost:8000/docs**.

---

## Quickstart (Docker)

```bash
docker compose up --build
```

---

## API Usage Examples

### Native Orchestration (`POST /v1/orchestrate`)

```bash
curl -X POST http://localhost:8000/v1/orchestrate \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [{"role": "user", "content": "Design a scalable SaaS architecture and compare trade-offs"}],
    "strategy": "synthesize"
  }'
```

### OpenAI-Compatible (`POST /v1/chat/completions`)

Works directly with any OpenAI SDK by pointing `base_url` to `http://localhost:8000/v1` and using virtual models (`auto`, `auto:quality`, `auto:fast`, `auto:economy`, `auto:synthesize`):

```bash
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "auto:synthesize",
    "messages": [{"role": "user", "content": "Compare microservices vs modular monolith"}]
  }'
```

---

## Documentation

- [01 — Requirements Specification](docs/01-requirements.md)
- [ADR-001 — Kernel-First & Provider-Agnostic Architecture](docs/adr/001-kernel-first-architecture.md)

## Roadmap (Post-MVP / SaaS v0.2+)

- Streaming responses (SSE) on `/v1/chat/completions`
- API key authentication, tenant quotas, and rate limiting
- Persistent usage/cost analytics (PostgreSQL) & semantic caching (Redis)
- Web dashboard for routing insights and provider health monitoring
