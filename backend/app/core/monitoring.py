"""Observability: Sentry error tracking and Prometheus metrics.

Sentry is a no-op when SENTRY_DSN is empty. Prometheus metrics are recorded per
request (labelled by the matched route template to keep cardinality bounded).
"""

from __future__ import annotations

import sentry_sdk
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from starlette.requests import Request

from app.config import settings
from app.core.logging import get_logger

logger = get_logger("app.monitoring")

REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "path", "status"],
)
REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "path"],
)


def init_sentry() -> None:
    """Initialise Sentry if a DSN is configured; otherwise do nothing."""
    if not settings.sentry_dsn:
        logger.info("Sentry disabled (no SENTRY_DSN)")
        return
    sentry_sdk.init(
        dsn=settings.sentry_dsn,
        environment=settings.environment,
        traces_sample_rate=settings.sentry_traces_sample_rate,
        send_default_pii=False,
    )
    logger.info("Sentry initialised")


def route_template(request: Request) -> str:
    """Matched route path template (e.g. /projects/{project_id}), to bound
    Prometheus label cardinality. Falls back to a placeholder for unmatched paths."""
    route = request.scope.get("route")
    path = getattr(route, "path", None)
    return path or "<unmatched>"


def record_request(method: str, path: str, status: int, duration_s: float) -> None:
    REQUEST_COUNT.labels(method=method, path=path, status=str(status)).inc()
    REQUEST_LATENCY.labels(method=method, path=path).observe(duration_s)


def metrics_response() -> tuple[bytes, str]:
    return generate_latest(), CONTENT_TYPE_LATEST
