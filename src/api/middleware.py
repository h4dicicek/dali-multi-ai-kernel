"""Production HTTP middleware: JSON access logging, X-Request-ID validation, security headers."""

from __future__ import annotations

import json
import logging
import re
import time
from datetime import UTC, datetime
from uuid import uuid4

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

logger = logging.getLogger("ai_kernel.access")

_VALID_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
MAX_REQUEST_BODY_BYTES = 25 * 1024 * 1024  # 25 MB DoS ceiling for multimodal uploads


def configure_logging(level: str = "INFO") -> None:
    """Configure clean stdout logging suitable for container & cloud log collectors."""
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(message)s",
    )


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Validates X-Request-ID, attaches HTTP security headers, and emits structured JSON logs."""

    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        incoming_id = request.headers.get("X-Request-ID", "")
        request_id = incoming_id if _VALID_REQUEST_ID_RE.match(incoming_id) else uuid4().hex
        request.state.request_id = request_id
        start = time.perf_counter()

        content_length = request.headers.get("content-length")
        if content_length is not None:
            try:
                if int(content_length) > MAX_REQUEST_BODY_BYTES:
                    return JSONResponse(
                        status_code=413,
                        content={"detail": "Request payload too large (max 25 MB)."},
                        headers={"X-Request-ID": request_id},
                    )
            except ValueError:
                return JSONResponse(
                    status_code=400,
                    content={"detail": "Invalid Content-Length header."},
                    headers={"X-Request-ID": request_id},
                )

        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000.0, 2)

        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"

        log_entry = {
            "timestamp": datetime.now(UTC).isoformat(),
            "event": "http_request",
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "duration_ms": duration_ms,
        }
        logger.info(json.dumps(log_entry))
        return response
