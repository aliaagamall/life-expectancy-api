import logging
import time
import uuid

from fastapi import Request
from fastapi.responses import JSONResponse

from app.errors import error_body
from app.logging_config import request_id_ctx

logger = logging.getLogger("app.request")


async def request_context_middleware(request: Request, call_next):
    """Adds a request id, times the request, logs it, and catches anything unhandled."""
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

        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        response.headers["X-Request-ID"] = request_id
        logger.info(
            "request_completed",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            },
        )
        return response
    finally:
        request_id_ctx.reset(token)