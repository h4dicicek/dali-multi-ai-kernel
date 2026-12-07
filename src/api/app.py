"""FastAPI application factory."""

from __future__ import annotations

from fastapi import FastAPI

from api.routes import router
from kernel.factory import build_kernel_from_settings
from kernel.orchestrator import AIKernel


def create_app(kernel: AIKernel | None = None) -> FastAPI:
    """Create and configure the FastAPI application wrapping AIKernel."""
    app = FastAPI(
        title="AI Orchestration Kernel API",
        description=(
            "Unified multi-AI API with smart routing, parallel synthesis, and automatic fallback."
        ),
        version="0.1.0",
    )
    app.state.kernel = kernel or build_kernel_from_settings()
    app.include_router(router)
    return app


# Default ASGI entrypoint for `uvicorn api.app:app --reload`
app = create_app()
