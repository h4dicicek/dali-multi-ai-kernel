# AI Combining Tool — Multi-AI Orchestration Kernel & SaaS Gateway

A kernel-first multi-AI orchestration engine and production-ready FastAPI SaaS gateway that analyzes incoming prompts, routes them to the optimal model(s), synthesizes or critiques outputs across multiple providers, caches repeated requests, meters real USD costs, and protects tenants with API keys, rate limits, and budget caps.

---

## Key Capabilities

### Core Orchestration Kernel (`src/kernel/`)
- **Smart Model Routing (`TaskAnalyzer` + `SmartRouter`):** Classifies prompts (`coding`, `reasoning`, `analysis`, `math`, `creative`, `fast_qa`, `general`) and scores models via strategy weights (`auto`, `quality`, `fast`, `economy`, `synthesize`, `critic`).
- **Multi-Model Parallel Synthesis (`synthesize`):** Executes top models from distinct providers in parallel (`asyncio.gather`) and merges their responses via a judge model with partial-failure resilience.
- **Critic-Refiner Pipeline (`critic`):** Producer model drafts a solution; a second independent provider critiques, verifies, and refines it (gracefully falling back to the draft if the critic fails).
- **Bounded TTL Response Cache (`TTLResponseCache`):** Returns repeated identical prompts in `0 ms` at `$0.00` cost with automatic TTL expiration and memory-bounded eviction.
- **Fault Tolerance (`CircuitBreaker` + Fallback):** Isolates repeatedly failing providers and seamlessly routes to the next healthy alternative.
- **Data-Driven Model Catalog (`models.json`):** Add or update models, capability scores, and token pricing without touching Python code.
- **Multi-Provider Support:** Async `httpx` adapters for **OpenAI-compatible APIs** (OpenAI, DeepSeek, Groq, Ollama), **Anthropic**, **Google Gemini**, plus a zero-key **`MockProvider`** for local development and CI.

### SaaS Gateway & Console (`src/saas/` & `src/api/`)
- **API Key Authentication:** Cryptographic `ak_live_...` keys stored as **SHA-256 hashes only** in SQLite (`AUTH_ENABLED=true`).
- **Sliding-Window Rate Limiting:** Per-tenant rolling request limits returning `HTTP 429 Too Many Requests`.
- **Real Cost Metering & Budget Caps:** Calculates exact USD costs from `models.json` token pricing and enforces optional `monthly_budget_usd` caps (`HTTP 402 Payment Required`).
- **OpenAI-Compatible Streaming (SSE):** `POST /v1/chat/completions` supports `"stream": true` and virtual models (`auto`, `auto:quality`, `auto:fast`, `auto:economy`, `auto:synthesize`, `auto:critic`).
- **Built-in 3-Tab SaaS Console (`http://localhost:8000`):** Interactive Playground + Routing Decision X-Ray, Live Usage History table, and Admin API Keys panel.

---

## Architecture

```text
ai_combining_tool/
├── models.json                  # External model capability & pricing catalog
├── Dockerfile                   # Production non-root Python 3.13 container
├── docker-compose.yml           # One-command container startup
├── .github/workflows/ci.yml     # GitHub Actions CI (ruff check, format, pytest)
├── src/
│   ├── config.py                # Environment-driven settings (pydantic-settings)
│   ├── kernel/
│   │   ├── types.py             # Core data contracts (SaaS-ready telemetry)
│   │   ├── cache.py             # Bounded in-memory TTL response cache
│   │   ├── factory.py           # Settings -> AIKernel wiring (real or mock)
│   │   ├── providers/           # BaseProvider, OpenAICompatible, Anthropic, Gemini, Mock
│   │   ├── registry/            # ModelRegistry (JSON loader) + CircuitBreaker
│   │   ├── router/              # TaskAnalyzer + multi-criteria SmartRouter
│   │   └── orchestrator/        # ResponseSynthesizer + AIKernel
│   ├── saas/
│   │   ├── store.py             # SQLite store (hashed API keys, usage logs & history)
│   │   └── rate_limiter.py      # Sliding-window per-tenant rate limiter
│   └── api/
│       ├── app.py               # FastAPI application factory
│       ├── dependencies.py      # Bearer auth, 402 budget check, 429 rate limit, admin guard
│       ├── schemas.py           # HTTP schemas (native, OpenAI-compatible, admin)
│       ├── streaming.py         # OpenAI-compatible SSE chunk streamer
│       ├── routes.py            # All REST & UI endpoints
│       └── static/index.html    # Built-in 3-tab SaaS Web Console
└── tests/                       # 40+ unit, integration, SaaS, streaming & API tests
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

# 3. (Optional) Configure real provider API keys & SaaS auth
cp .env.example .env
# Without provider keys, the kernel automatically uses MockProvider for safe testing.

# 4. Run linter, formatter check, and full test suite
ruff check .
ruff format --check .
pytest

# 5. Start the API & Web Console
uvicorn api.app:app --reload
```

- **Web Console (Playground, History, Admin Keys):** `http://localhost:8000`
- **Interactive Swagger API Docs:** `http://localhost:8000/docs`

## Quickstart (Docker)

```bash
docker compose up --build
```

---

## API Endpoints

| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Public | Built-in 3-tab SaaS Web Console |
| `GET` | `/health` | Public | Service status & per-provider Circuit Breaker states |
| `GET` | `/v1/models` | Public | Registered models, speed & cost-efficiency profiles |
| `POST` | `/v1/orchestrate` | Bearer* | Smart routing, `synthesize`, or `critic` with full Routing X-Ray |
| `POST` | `/v1/chat/completions` | Bearer* | OpenAI SDK-compatible endpoint (supports `stream: true`) |
| `GET` | `/v1/usage` | Bearer* | Aggregated request, token, cost, and latency summary |
| `GET` | `/v1/usage/history` | Bearer* | Recent execution logs (newest first) |
| `GET` | `/v1/admin/keys` | `X-Admin-Key` | List issued tenant API key metadata |
| `POST` | `/v1/admin/keys` | `X-Admin-Key` | Issue a new `ak_live_...` key with rate limit & budget cap |
| `DELETE` | `/v1/admin/keys/{key_id}` | `X-Admin-Key` | Revoke an existing API key |

*\*Bearer authentication is enforced when `AUTH_ENABLED=true` in `.env`.*

---

## Usage Examples

### Native Orchestration (`POST /v1/orchestrate`)

```bash
curl -X POST http://localhost:8000/v1/orchestrate \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [{"role": "user", "content": "Design a scalable SaaS architecture and compare trade-offs"}],
    "strategy": "synthesize"
  }'
```

### OpenAI-Compatible Streaming (`POST /v1/chat/completions`)

```bash
curl -N -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "auto:critic",
    "stream": true,
    "messages": [{"role": "user", "content": "Write a thread-safe LRU cache in Python"}]
  }'
```

### Issue a Tenant API Key (`POST /v1/admin/keys`)

```bash
curl -X POST http://localhost:8000/v1/admin/keys \
  -H "Content-Type: application/json" \
  -H "X-Admin-Key: your-admin-secret" \
  -d '{
    "tenant_id": "acme-corp",
    "name": "production",
    "rate_limit_per_minute": 60,
    "monthly_budget_usd": 25.0
  }'
```

---

## Documentation

- [01 — Requirements Specification](docs/01-requirements.md)
- [02 — Production Deployment Guide](docs/02-deployment.md)
- [ADR-001 — Kernel-First & Provider-Agnostic Architecture](docs/adr/001-kernel-first-architecture.md)

## Next Milestones

- Production deployment package (structured JSON logging, CORS, Render/Railway/Fly.io configs)
- PostgreSQL backend adapter & Redis distributed rate limiter/cache for multi-instance scaling
- Native token-by-token upstream provider streaming
