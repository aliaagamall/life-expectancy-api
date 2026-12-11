import json
from pathlib import Path

import joblib
import pandas as pd


class ModelService:
    """Loads the saved pipeline + metadata once and serves predictions."""

    def __init__(self, model_path: Path, metadata_path: Path):
        self.pipeline = joblib.load(model_path)
        self.metadata = json.loads(Path(metadata_path).read_text())
        self.features: list[str] = self.metadata["features"]

    def predict(self, model_input: dict) -> float:
        # columns= guarantees the exact column order the pipeline was trained on
        row = pd.DataFrame([model_input], columns=self.features)
        return float(self.pipeline.predict(row)[0])