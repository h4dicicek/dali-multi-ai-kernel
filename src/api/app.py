"""FastAPI application factory."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from api.middleware import BodySizeLimitMiddleware, RequestLoggingMiddleware, configure_logging
from api.routes import router
from config import Settings
from kernel.discovery import discover_ollama_models
from kernel.factory import build_kernel_from_settings
from kernel.orchestrator import AIKernel
from saas import SaaSStore, SlidingWindowRateLimiter

_STATIC_DIR = Path(__file__).resolve().parent / "static"


def create_app(
    kernel: AIKernel | None = None,
    *,
    settings: Settings | None = None,
    store: SaaSStore | None = None,
    rate_limiter: SlidingWindowRateLimiter | None = None,
    auth_enabled: bool | None = None,
    admin_api_key: str | None = None,
) -> FastAPI:
    """Create and configure the FastAPI application wrapping AIKernel and SaaS services."""
    resolved_settings = settings or Settings()
    configure_logging(resolved_settings.log_level)

    is_prod = resolved_settings.app_env.lower() == "production"
    show_docs = (
        (not is_prod) if resolved_settings.expose_docs is None else resolved_settings.expose_docs
    )
    owns_store = store is None

    @asynccontextmanager
    async def _lifespan(application: FastAPI) -> AsyncIterator[None]:
        pooled_client = httpx.AsyncClient(
            limits=httpx.Limits(max_connections=100, max_keepalive_connections=20),
        )
        application.state.http_client = pooled_client
        bound_providers = []
        for prov in application.state.kernel.providers.values():
            if hasattr(prov, "_external_client") and prov._external_client is None:
                prov._external_client = pooled_client
                bound_providers.append(prov)
        if resolved_settings.ollama_base_url:
            await discover_ollama_models(
                resolved_settings.ollama_base_url,
                application.state.kernel.registry,
                client=pooled_client,
            )
        try:
            yield
        finally:
            for prov in bound_providers:
                prov._external_client = None
            await pooled_client.aclose()
            application.state.http_client = None
            if owns_store:
                application.state.store.close()

    app = FastAPI(
        title="Dali Multi-AI Kernel API",
        description=(
            "Unified multi-AI API with zero-choice smart routing, parallel synthesis, "
            "critic-refiner verification, and automatic fallback."
        ),
        version="1.2.0",
        docs_url="/docs" if show_docs else None,
        redoc_url="/redoc" if show_docs else None,
        openapi_url="/openapi.json" if show_docs else None,
        lifespan=_lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.parsed_cors_origins(),
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(BodySizeLimitMiddleware)

    app.state.kernel = kernel or build_kernel_from_settings(resolved_settings)
    app.state.store = store or SaaSStore(db_path=resolved_settings.database_path)
    app.state.http_client = None
    app.state.ollama_base_url = resolved_settings.ollama_base_url
    app.state.rate_limiter = rate_limiter or SlidingWindowRateLimiter()
    app.state.admin_rate_limiter = SlidingWindowRateLimiter(window_seconds=60.0)
    app.state.auth_enabled = (
        resolved_settings.auth_enabled if auth_enabled is None else auth_enabled
    )
    app.state.admin_api_key = (
        resolved_settings.admin_api_key if admin_api_key is None else admin_api_key
    )
    app.mount("/static", StaticFiles(directory=str(_STATIC_DIR)), name="static")
    app.include_router(router)
    return app


# Default ASGI entrypoint for `uvicorn api.app:app --reload`
app = create_app()
