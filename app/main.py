from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request

from app import config
from app.model_service import ModelService
from app.schemas import COLUMN_MAP, PredictionRequest, PredictionResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    service = ModelService(config.MODEL_PATH, config.METADATA_PATH)

    # fail fast if the request schema and the trained features ever drift apart
    expected = {COLUMN_MAP.get(f, f) for f in PredictionRequest.model_fields}
    if expected != set(service.features):
        raise RuntimeError("Request schema does not match the model features in metadata.json")

    app.state.model_service = service
    yield


app = FastAPI(title="Life Expectancy API", version="1.0.0", lifespan=lifespan)


def get_service(request: Request) -> ModelService:
    return request.app.state.model_service


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/model-info")
def model_info(service: ModelService = Depends(get_service)):
    meta = service.metadata
    keys = ("model_name", "model_version", "trained_at", "features", "metrics")
    return {k: meta[k] for k in keys}


@app.post("/predict", response_model=PredictionResponse)
def predict(payload: PredictionRequest, service: ModelService = Depends(get_service)):
    prediction = service.predict(payload.to_model_input())
    return PredictionResponse(
        predicted_life_expectancy=round(prediction, 2),
        model_name=service.metadata["model_name"],
        model_version=service.metadata["model_version"],
    )