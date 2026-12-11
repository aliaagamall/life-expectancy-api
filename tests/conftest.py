import json
import os
from pathlib import Path

os.environ["LOG_FILE"] = ""  

import pytest
from fastapi.testclient import TestClient

from app.main import app

PAYLOAD_PATH = Path(__file__).parent / "sample_payload.json"


@pytest.fixture(scope="session")
def client():
    # the `with` block runs the lifespan, so the real model gets loaded
    with TestClient(app) as c:
        yield c


@pytest.fixture
def payload():
    return json.loads(PAYLOAD_PATH.read_text())