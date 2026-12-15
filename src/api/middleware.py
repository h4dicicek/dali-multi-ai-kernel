"""Production HTTP middleware: JSON access logging, body-size DoS guard, and security headers."""

from __future__ import annotations

import json
import logging
import re
import time
from datetime import UTC, datetime
from uuid import uuid4

from fastapi import HTTPException, Response
from fastapi.responses import JSONResponse
from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

logger = logging.getLogger("ai_kernel.access")

_VALID_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
MAX_REQUEST_BODY_BYTES = 25 * 1024 * 1024  # 25 MB DoS ceiling for multimodal uploads

_SECURITY_HEADERS: dict[str, str] = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
    "Content-Security-Policy": (
        "default-src 'self'; "
        "script-src 'self' https://cdn.jsdelivr.net; "
        "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
        "font-src 'self' https://cdn.jsdelivr.net data:; "
        "img-src 'self' data: blob:; "
        "connect-src 'self'; "
        "frame-src 'self'; "
        "object-src 'none'; "
        "base-uri 'self'; "
        "form-action 'self'"
    ),
}

_PREVIEW_FRAME_CSP = (
    "default-src 'none'; "
    "script-src 'unsafe-inline' https://cdn.jsdelivr.net; "
    "style-src 'unsafe-inline' https://cdn.jsdelivr.net; "
    "img-src * data: blob:; "
    "font-src https://cdn.jsdelivr.net data:; "
    "connect-src 'none'; "
    "object-src 'none'; "
    "base-uri 'none'"
)


class _PayloadTooLargeError(HTTPException):
    """Raised when an incoming HTTP body stream exceeds MAX_REQUEST_BODY_BYTES."""

    def __init__(self) -> None:
        super().__init__(status_code=413, detail="Request payload too large (max 25 MB).")


def apply_security_headers(
    response: Response,
    request_id: str,
    *,
    path: str = "",
) -> Response:
    """Attach X-Request-ID and standard HTTP security headers to any response."""
    response.headers["X-Request-ID"] = request_id
    for key, value in _SECURITY_HEADERS.items():
        response.headers[key] = value
    if path == "/static/preview.html":
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        response.headers["Content-Security-Policy"] = _PREVIEW_FRAME_CSP
    return response


def configure_logging(level: str = "INFO") -> None:
    """Configure clean stdout logging suitable for container & cloud log collectors."""
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(message)s",
    )


class BodySizeLimitMiddleware:
    """Pure ASGI body-size guard enforcing MAX_REQUEST_BODY_BYTES on both fixed & chunked bodies."""

    def __init__(self, app: ASGIApp, max_bytes: int = MAX_REQUEST_BODY_BYTES) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        raw_headers = {k.lower(): v for k, v in scope.get("headers", [])}
        raw_req_id = raw_headers.get(b"x-request-id", b"").decode("latin1", errors="ignore")
        request_id = raw_req_id if _VALID_REQUEST_ID_RE.match(raw_req_id) else uuid4().hex

        if b"content-length" in raw_headers:
            try:
                declared_len = int(raw_headers[b"content-length"].decode("latin1"))
            except ValueError:
                err_resp = apply_security_headers(
                    JSONResponse(
                        status_code=400, content={"detail": "Invalid Content-Length header."}
                    ),
                    request_id,
                )
                await err_resp(scope, receive, send)
                return
            if declared_len > self.max_bytes:
                err_resp = apply_security_headers(
                    JSONResponse(
                        status_code=413,
                        content={"detail": "Request payload too large (max 25 MB)."},
                    ),
                    request_id,
                )
                await err_resp(scope, receive, send)
                return

        received_bytes = 0
        response_started = False

        async def _guarded_receive() -> Message:
            nonlocal received_bytes
            message = await receive()
            if message.get("type") == "http.request":
                chunk = message.get("body", b"")
                received_bytes += len(chunk)
                if received_bytes > self.max_bytes:
                    raise _PayloadTooLargeError()
            return message

        async def _tracking_send(message: Message) -> None:
            nonlocal response_started
            if message.get("type") == "http.response.start":
                response_started = True
            await send(message)

        try:
            await self.app(scope, _guarded_receive, _tracking_send)
        except _PayloadTooLargeError:
            if not response_started:
                err_resp = apply_security_headers(
                    JSONResponse(
                        status_code=413,
                        content={"detail": "Request payload too large (max 25 MB)."},
                    ),
                    request_id,
                    path=scope.get("path", ""),
                )
                await err_resp(scope, receive, send)


class RequestLoggingMiddleware:
    """Pure ASGI middleware validating X-Request-ID, attaching security headers, and logging."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        raw_headers = {k.lower(): v for k, v in scope.get("headers", [])}
        incoming_id = raw_headers.get(b"x-request-id", b"").decode("latin1", errors="ignore")
        request_id = incoming_id if _VALID_REQUEST_ID_RE.match(incoming_id) else uuid4().hex
        scope.setdefault("state", {})["request_id"] = request_id

        path = scope.get("path", "")
        method = scope.get("method", "GET")
        status_code = 500
        start = time.perf_counter()

        async def _send_with_headers(message: Message) -> None:
            nonlocal status_code
            if message.get("type") == "http.response.start":
                status_code = int(message.get("status", 200))
                headers = MutableHeaders(scope=message)
                headers["X-Request-ID"] = request_id
                for key, value in _SECURITY_HEADERS.items():
                    headers[key] = value
                if path == "/static/preview.html":
                    headers["X-Frame-Options"] = "SAMEORIGIN"
                    headers["Content-Security-Policy"] = _PREVIEW_FRAME_CSP
            await send(message)

        await self.app(scope, receive, _send_with_headers)
        duration_ms = round((time.perf_counter() - start) * 1000.0, 2)

        log_entry = {
            "timestamp": datetime.now(UTC).isoformat(),
            "event": "http_request",
            "request_id": request_id,
            "method": method,
            "path": path,
            "status_code": status_code,
            "duration_ms": duration_ms,
        }
        logger.info(json.dumps(log_entry))
