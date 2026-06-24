"""Application error types and consistent error-response handling.

Error responses keep FastAPI's `detail` field (so existing clients keep working)
and add a stable `code` and the correlating `request_id`:

    {"detail": "Project not found", "code": "not_found", "request_id": "..."}

Unhandled exceptions are logged with a full traceback and returned as a sanitized
500 — internal details never leak to the client.
"""

from __future__ import annotations

import sentry_sdk
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.logging import get_logger, request_id_ctx

logger = get_logger("app.error")


class AppError(Exception):
    """Base class for expected, domain-level errors mapped to HTTP responses."""

    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR
    code: str = "internal_error"

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        code: str | None = None,
    ):
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code
        if code is not None:
            self.code = code


class NotFoundError(AppError):
    status_code = status.HTTP_404_NOT_FOUND
    code = "not_found"


class ConflictError(AppError):
    status_code = status.HTTP_409_CONFLICT
    code = "conflict"


class BadRequestError(AppError):
    status_code = status.HTTP_400_BAD_REQUEST
    code = "bad_request"


class CalculationError(AppError):
    """Raised when the costing engine cannot produce a result for the inputs."""

    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    code = "calculation_failed"


def _envelope(detail: object, code: str) -> dict[str, object]:
    body: dict[str, object] = {"detail": detail, "code": code}
    rid = request_id_ctx.get()
    if rid:
        body["request_id"] = rid
    return body


def register_exception_handlers(app: FastAPI) -> None:
    """Attach handlers that produce the consistent error envelope."""

    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_envelope(exc.message, exc.code),
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        # Preserve the original detail; tag with a generic code for the status.
        code = "http_error" if exc.status_code < 500 else "internal_error"
        return JSONResponse(
            status_code=exc.status_code,
            content=_envelope(exc.detail, code),
            headers=getattr(exc, "headers", None),
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=_envelope(exc.errors(), "validation_error"),
        )

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception) -> JSONResponse:
        sentry_sdk.capture_exception(exc)  # no-op when Sentry is disabled
        logger.exception(
            "Unhandled exception",
            extra={"extra_fields": {"path": request.url.path, "method": request.method}},
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=_envelope("Internal server error", "internal_error"),
        )
