import json
from pathlib import Path

import joblib
import pandas as pd


class PredictionError(Exception):
    """The model failed to produce a prediction for an otherwise valid request."""


class ModelService:
    """Loads the saved pipeline + metadata once and serves predictions."""

    def __init__(self, model_path: Path, metadata_path: Path):
        self.pipeline = joblib.load(model_path)
        self.metadata = json.loads(Path(metadata_path).read_text())
        self.features: list[str] = self.metadata["features"]

    def predict(self, model_input: dict) -> float:
        try:
            # columns= guarantees the exact column order the pipeline was trained on
            row = pd.DataFrame([model_input], columns=self.features)
            return float(self.pipeline.predict(row)[0])
        except Exception as exc:
            raise PredictionError("Model failed to produce a prediction") from exc