import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from app import config
from app.errors import register_exception_handlers
from app.logging_config import setup_logging
from app.metrics import MODEL_INFO, PREDICTED_VALUE, PREDICTIONS_TOTAL
from app.middleware import request_context_middleware
from app.model_service import ModelService
from app.schemas import COLUMN_MAP, PredictionRequest, PredictionResponse

setup_logging(config.LOG_LEVEL, Path(config.LOG_FILE) if config.LOG_FILE else None)
logger = logging.getLogger("app")


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        service = ModelService(config.MODEL_PATH, config.METADATA_PATH)
    except Exception:
        logger.critical("model_load_failed", exc_info=True)
        raise

    # fail fast if the request schema and the trained features ever drift apart
    expected = {COLUMN_MAP.get(f, f) for f in PredictionRequest.model_fields}
    if expected != set(service.features):
        logger.critical("schema_mismatch", extra={"expected": sorted(expected), "model_features": service.features})
        raise RuntimeError("Request schema does not match the model features in metadata.json")

    app.state.model_service = service
    logger.info(
        "model_loaded",
        extra={
            "model_name": service.metadata["model_name"],
            "model_version": service.metadata["model_version"],
            "n_features": len(service.features),
        },
    )
    MODEL_INFO.labels(service.metadata["model_name"], service.metadata["model_version"]).set(1)
    yield
    logger.info("shutdown")


app = FastAPI(title="Life Expectancy API", version="1.0.0", lifespan=lifespan)
app.middleware("http")(request_context_middleware)
register_exception_handlers(app)


def get_service(request: Request) -> ModelService:
    return request.app.state.model_service


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/metrics", include_in_schema=False)
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/model-info")
def model_info(service: ModelService = Depends(get_service)):
    meta = service.metadata
    keys = ("model_name", "model_version", "trained_at", "features", "metrics")
    return {k: meta[k] for k in keys}


@app.post("/predict", response_model=PredictionResponse)
def predict(payload: PredictionRequest, service: ModelService = Depends(get_service)):
    prediction = round(service.predict(payload.to_model_input()), 2)
    PREDICTIONS_TOTAL.labels(payload.status).inc()
    PREDICTED_VALUE.observe(prediction)
    logger.info(
        "prediction_made",
        extra={
            "prediction": prediction,
            "development_status": payload.status,
            "model_name": service.metadata["model_name"],
            "model_version": service.metadata["model_version"],
        },
    )
    return PredictionResponse(
        predicted_life_expectancy=prediction,
        model_name=service.metadata["model_name"],
        model_version=service.metadata["model_version"],
    )