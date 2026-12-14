# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in **Dali Multi-AI Kernel**, please do **not** open a public GitHub issue with exploit details.

Instead, report it privately via GitHub Security Advisories (Repository -> **Security** -> **Advisories** -> **Report a vulnerability**) or contact the maintainer directly. Please include:
- A clear description of the vulnerability and affected file/endpoint
- Steps to reproduce (minimal proof of concept)
- Potential impact and suggested remediation (if known)

## Built-In Security Controls

- **API Keys:** 256-bit cryptographically random `ak_live_...` tokens; only SHA-256 hashes are stored in SQLite.
- **Admin Endpoints:** Protected by constant-time `secrets.compare_digest` validation and IP-based brute-force rate limiting.
- **Multi-Tenant Isolation:** Projects, conversations, messages, usage logs, and the in-memory TTL response cache are strictly scoped by `tenant_id`.
- **Input & Cost Bounds:** Request payload size, message length, `max_tokens`, per-minute rate limits (`HTTP 429`), and calendar-month USD budget caps (`HTTP 402`).
- **HTTP & UI Hardening:** Security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`), `X-Request-ID` validation, escaped HTML rendering, and automatic hiding of `/docs` in `APP_ENV=production`.
