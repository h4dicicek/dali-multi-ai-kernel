# 02 — Production Deployment Guide

This guide covers deploying the **AI Orchestration Kernel & SaaS Gateway** to the cloud for early users or production workloads.

---

## Pre-Deployment Security Checklist

1. Set **`AUTH_ENABLED=true`** so all `/v1/orchestrate`, `/v1/chat/completions`, and `/v1/usage*` endpoints require a valid `Authorization: Bearer ak_live_...` token.
2. Set a strong, random **`ADMIN_API_KEY`** (at least 32 characters) for `GET/POST/DELETE /v1/admin/keys`.
3. Restrict **`CORS_ORIGINS`** to your actual frontend domain(s) (comma-separated, e.g., `https://app.yourdomain.com`).
4. Configure at least **two** AI provider API keys (`GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `DEEPSEEK_API_KEY`) to unlock real multi-provider synthesis, critic-refiner, and cross-provider fallback.

---

## Option 1: One-Click Deploy on Render (Blueprint)

This repository includes a ready-to-use `render.yaml` Blueprint:

1. Push your repository to GitHub.
2. Go to **Render Dashboard -> New -> Blueprint** and select `dali-multi-ai-kernel`.
3. Render automatically reads `render.yaml`, builds the `Dockerfile`, generates a strong `ADMIN_API_KEY`, and enables `/health` checks.
4. Paste your provider API keys (`GEMINI_API_KEY`, `GROQ_API_KEY`, etc.) when prompted and click **Apply**.
5. Once live, open `https://<your-service>.onrender.com` -> **Admin Keys** tab -> paste your `ADMIN_API_KEY` from Render Environment settings -> issue `ak_live_...` keys for your early users!

---

## Option 2: Deploy on Railway

1. Go to **Railway -> New Project -> Deploy from GitHub Repo**.
2. Railway automatically detects the `Dockerfile` and binds the dynamic `$PORT`.
3. Add environment variables: `AUTH_ENABLED=true`, `ADMIN_API_KEY=<secret>`, and your provider keys.
4. Generate a public domain in Railway Networking settings.

---

## Option 3: Self-Host on a VPS (Docker Compose)

```bash
git clone https://github.com/h4dicicek/dali-multi-ai-kernel.git
cd dali-multi-ai-kernel
cp .env.example .env
# Edit .env: set AUTH_ENABLED=true, ADMIN_API_KEY, and provider API keys
docker compose up -d --build
```

Put **Caddy** or **Nginx** in front of port `8000` for automatic HTTPS (Let's Encrypt).

---

## Observability

Every HTTP request emits a structured JSON log line to stdout (compatible with Render Logs, Datadog, CloudWatch, and Loki) and returns an `X-Request-ID` header for end-to-end tracing:

```json
{"timestamp": "2026-12-10T10:00:00+00:00", "event": "http_request", "request_id": "...", "method": "POST", "path": "/v1/orchestrate", "status_code": 200, "duration_ms": 412.5}
```
