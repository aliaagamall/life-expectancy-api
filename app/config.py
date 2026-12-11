import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_PATH = Path(os.getenv("MODEL_PATH", BASE_DIR / "artifacts" / "life_expectancy_pipeline.joblib"))
METADATA_PATH = Path(os.getenv("METADATA_PATH", BASE_DIR / "artifacts" / "metadata.json"))
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = os.getenv("LOG_FILE", str(BASE_DIR / "logs" / "app.log"))  