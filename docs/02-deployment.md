# 02 — Production Deployment Guide

This guide covers deploying **Dali Multi-AI Kernel (`v1.1.0+`)** to the cloud or self-hosted infrastructure.

---

## Pre-Deployment Security Checklist

1. Set **`APP_ENV=production`** (automatically hides `/docs`, `/redoc`, and `/openapi.json` unless `EXPOSE_DOCS=true`).
2. Set **`AUTH_ENABLED=true`** so all orchestration, workspace, and usage endpoints require a valid `Authorization: Bearer ak_live_...` token.
3. Set a strong, random **`ADMIN_API_KEY`** (at least 32 characters) for `GET/POST/DELETE /v1/admin/keys`.
4. Restrict **`CORS_ORIGINS`** to your actual frontend domain(s) (comma-separated, e.g., `https://ai.yourdomain.com`).
5. Configure at least **two** AI provider API keys (`GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `DEEPSEEK_API_KEY`, `OPENROUTER_API_KEY`, or `OLLAMA_BASE_URL`) to unlock real multi-provider synthesis, critic-refiner verification, and cross-provider fallback.

---

## Option 1: One-Click Deploy on Render (Blueprint)

This repository includes a ready-to-use `render.yaml` Blueprint:

1. Push your repository to GitHub.
2. Go to **Render Dashboard -> New -> Blueprint** and select `dali-multi-ai-kernel`.
3. Render automatically reads `render.yaml`, builds the non-root `Dockerfile`, generates a strong `ADMIN_API_KEY`, and enables `/health` checks.
4. Paste your provider API keys when prompted and click **Apply**.
5. Once live, open `https://<your-service>.onrender.com` -> **Admin Keys** -> paste your `ADMIN_API_KEY` -> issue `ak_live_...` keys (with optional per-minute rate limits and monthly USD budget caps) -> enter your issued `ak_live_...` key in the **API Key** modal (persisted in `sessionStorage` for your browser session).

---

## Option 2: Deploy on Railway

1. Go to **Railway -> New Project -> Deploy from GitHub Repo**.
2. Railway automatically detects the `Dockerfile` (with built-in `/health` `HEALTHCHECK`) and binds the dynamic `$PORT`.
3. Add environment variables: `APP_ENV=production`, `AUTH_ENABLED=true`, `ADMIN_API_KEY=<secret>`, and your provider keys.
4. Attach a persistent volume at `/app/data` so SQLite keys, usage logs, projects, conversations, and attachments persist across redeploys.

---

## Option 3: Self-Host on a VPS (Docker Compose)

```bash
git clone https://github.com/h4dicicek/dali-multi-ai-kernel.git
cd dali-multi-ai-kernel
cp .env.example .env
# Edit .env: set APP_ENV=production, AUTH_ENABLED=true, ADMIN_API_KEY, and provider keys
docker compose up -d --build
```

`docker-compose.yml` mounts `./data:/app/data` automatically. Put **Caddy** or **Nginx** in front of port `8000` for automatic HTTPS (Let's Encrypt); remember to set `proxy_buffering off;` in Nginx so real-time SSE token streaming flows without buffering delays.

---

## Runtime & Observability

- **Connection Pooling & Clean Shutdown:** FastAPI `lifespan` manages a shared `httpx.AsyncClient` connection pool across all configured providers and cleanly closes HTTP sockets and owned SQLite connections on shutdown.
- **Structured JSON Logs & Security Headers:** Every HTTP response carries `X-Request-ID`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, and `Permissions-Policy`, and emits structured JSON access logs to `stdout`.
