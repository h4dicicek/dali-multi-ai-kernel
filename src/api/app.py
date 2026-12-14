"""FastAPI application factory."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.middleware import RequestLoggingMiddleware, configure_logging
from api.routes import router
from config import Settings
from kernel.factory import build_kernel_from_settings
from kernel.orchestrator import AIKernel
from saas import SaaSStore, SlidingWindowRateLimiter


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

    app = FastAPI(
        title="Dali Multi-AI Kernel API",
        description=(
            "Unified multi-AI API with zero-choice smart routing, parallel synthesis, "
            "critic-refiner verification, and automatic fallback."
        ),
        version="1.0.0",
        docs_url="/docs" if show_docs else None,
        redoc_url="/redoc" if show_docs else None,
        openapi_url="/openapi.json" if show_docs else None,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.parsed_cors_origins(),
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestLoggingMiddleware)

    app.state.kernel = kernel or build_kernel_from_settings(resolved_settings)
    app.state.store = store or SaaSStore(db_path=resolved_settings.database_path)
    app.state.rate_limiter = rate_limiter or SlidingWindowRateLimiter()
    app.state.admin_rate_limiter = SlidingWindowRateLimiter(window_seconds=60.0)
    app.state.auth_enabled = (
        resolved_settings.auth_enabled if auth_enabled is None else auth_enabled
    )
    app.state.admin_api_key = (
        resolved_settings.admin_api_key if admin_api_key is None else admin_api_key
    )
    app.include_router(router)
    return app


# Default ASGI entrypoint for `uvicorn api.app:app --reload`
app = create_app()
