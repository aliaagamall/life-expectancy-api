import logging
import time
import uuid

from fastapi import Request
from fastapi.responses import JSONResponse

from app.errors import error_body
from app.logging_config import request_id_ctx
from app.metrics import REQUEST_DURATION, REQUESTS_TOTAL

logger = logging.getLogger("app.request")


async def request_context_middleware(request: Request, call_next):
    """Adds a request id, times the request, logs it, records metrics, and catches anything unhandled."""
    request_id = (request.headers.get("X-Request-ID") or str(uuid.uuid4()))[:64]
    token = request_id_ctx.set(request_id)
    start = time.perf_counter()
    try:
        try:
            response = await call_next(request)
        except Exception:
            logger.exception("unhandled_exception", extra={"method": request.method, "path": request.url.path})
            response = JSONResponse(
                status_code=500,
                content=error_body("internal_error", "Internal server error"),
            )

        elapsed = time.perf_counter() - start
        response.headers["X-Request-ID"] = request_id

        route = request.scope.get("route")
        path_label = route.path if route else "unmatched"
        is_metrics_scrape = path_label == "/metrics"

        if not is_metrics_scrape:
            REQUESTS_TOTAL.labels(request.method, path_label, str(response.status_code)).inc()
            REQUEST_DURATION.labels(request.method, path_label).observe(elapsed)

        log = logger.debug if is_metrics_scrape else logger.info  
        log(
            "request_completed",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": round(elapsed * 1000, 2),
            },
        )
        return response
    finally:
        request_id_ctx.reset(token)