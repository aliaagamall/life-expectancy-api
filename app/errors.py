import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.logging_config import request_id_ctx
from app.model_service import PredictionError
from app.metrics import PREDICTION_FAILURES

logger = logging.getLogger("app.errors")

_HTTP_CODES = {404: "not_found", 405: "method_not_allowed"}


def error_body(code: str, message: str, details: list | None = None) -> dict:
    """Every error the API returns has this exact shape."""
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details or [],
            "request_id": request_id_ctx.get(),
        }
    }


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError):
        details = [
            {
                "field": ".".join(str(part) for part in err["loc"] if part != "body" and not isinstance(part, int)) or "body",
                "message": err["msg"],
                "type": err["type"],
            }
            for err in exc.errors()
        ]
        logger.warning("validation_failed", extra={"path": request.url.path, "errors": details})
        return JSONResponse(
            status_code=422,
            content=error_body("validation_error", "Invalid request payload", details),
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(request: Request, exc: StarletteHTTPException):
        code = _HTTP_CODES.get(exc.status_code, "http_error")
        return JSONResponse(
            status_code=exc.status_code,
            content=error_body(code, str(exc.detail)),
            headers=exc.headers,
        )

    @app.exception_handler(PredictionError)
    async def prediction_error_handler(request: Request, exc: PredictionError):
        PREDICTION_FAILURES.inc()
        logger.error("prediction_failed", exc_info=exc)
        return JSONResponse(
            status_code=500,
            content=error_body("prediction_failed", "The model could not produce a prediction"),
        )