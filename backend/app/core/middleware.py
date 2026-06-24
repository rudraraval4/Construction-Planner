"""HTTP middleware: request-ID correlation, access logging, and CSRF protection."""

from __future__ import annotations

import time
import uuid
from collections.abc import Awaitable, Callable

import sentry_sdk
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.config import settings
from app.core.cookies import ACCESS_COOKIE, CSRF_COOKIE, REFRESH_COOKIE
from app.core.logging import get_logger, request_id_ctx
from app.core.monitoring import record_request, route_template

logger = get_logger("app.access")

REQUEST_ID_HEADER = "X-Request-ID"
CSRF_HEADER = "X-CSRF-Token"

# Conservative defaults; the SPA is served separately so the app's own CSP is minimal.
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
}


def _apply_security_headers(response: Response) -> None:
    for k, v in SECURITY_HEADERS.items():
        response.headers.setdefault(k, v)
    if settings.is_production:
        response.headers.setdefault(
            "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
        )


SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS", "TRACE"})
# Bootstrap endpoints: no session/CSRF cookie exists yet when these are called.
CSRF_EXEMPT_PATHS = frozenset({"/auth/login", "/auth/register"})


def _csrf_check(request: Request) -> Response | None:
    """Double-submit CSRF check. Returns a 403 response on failure, else None.

    Only applies to cookie-authenticated, state-changing requests. Bearer/header
    auth (e.g. API clients) is not subject to CSRF because it isn't sent ambiently.
    """
    if request.method in SAFE_METHODS or request.url.path in CSRF_EXEMPT_PATHS:
        return None
    has_auth_cookie = ACCESS_COOKIE in request.cookies or REFRESH_COOKIE in request.cookies
    if not has_auth_cookie:
        return None

    cookie_token = request.cookies.get(CSRF_COOKIE)
    header_token = request.headers.get(CSRF_HEADER)
    if not cookie_token or not header_token or cookie_token != header_token:
        body: dict[str, object] = {"detail": "CSRF token missing or invalid", "code": "csrf_failed"}
        rid = request_id_ctx.get()
        if rid:
            body["request_id"] = rid
        return JSONResponse(status_code=403, content=body)
    return None


async def request_context_middleware(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Assign each request an ID, enforce CSRF, record metrics, and log access."""
    rid = request.headers.get(REQUEST_ID_HEADER) or uuid.uuid4().hex
    token = request_id_ctx.set(rid)
    sentry_sdk.set_tag("request_id", rid)  # no-op when Sentry is disabled
    start = time.perf_counter()
    try:
        csrf_failure = _csrf_check(request)
        response = csrf_failure if csrf_failure is not None else await call_next(request)
    finally:
        request_id_ctx.reset(token)

    duration_s = time.perf_counter() - start
    response.headers[REQUEST_ID_HEADER] = rid
    _apply_security_headers(response)

    if settings.metrics_enabled:
        record_request(request.method, route_template(request), response.status_code, duration_s)

    logger.info(
        "request",
        extra={
            "extra_fields": {
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "duration_ms": round(duration_s * 1000, 2),
                "request_id": rid,
            }
        },
    )
    return response
