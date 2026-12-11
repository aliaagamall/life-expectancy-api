import json

import pytest

from app.schemas import COLUMN_MAP, PredictionRequest


def assert_error(response, status, code):
    assert response.status_code == status
    error = response.json()["error"]
    assert error["code"] == code
    assert set(error) == {"code", "message", "details", "request_id"}
    assert error["request_id"] == response.headers["X-Request-ID"]
    return error


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_model_info(client):
    body = client.get("/model-info").json()
    assert {"model_name", "model_version", "trained_at", "features", "metrics"} <= set(body)


def test_request_id_is_echoed(client):
    response = client.get("/health", headers={"X-Request-ID": "test-1"})
    assert response.headers["X-Request-ID"] == "test-1"


def test_predict_ok(client, payload):
    response = client.post("/predict", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["unit"] == "years"
    assert 30 < body["predicted_life_expectancy"] < 100
    assert body["model_name"] and body["model_version"]


def test_predict_accepts_both_statuses(client, payload):
    for status in ("Developed", "Developing"):
        assert client.post("/predict", json={**payload, "status": status}).status_code == 200


@pytest.mark.parametrize(
    "field, value",
    [
        ("polio", 150),
        ("polio", -1),
        ("hepatitis_b", 101),
        ("adult_mortality", -5),
        ("population", 0),
        ("schooling", "abc"),
        ("status", "Other"),
    ],
)
def test_invalid_value_is_rejected(client, payload, field, value):
    error = assert_error(client.post("/predict", json={**payload, field: value}), 422, "validation_error")
    assert error["details"][0]["field"] == field


def test_missing_field(client, payload):
    payload.pop("gdp")
    error = assert_error(client.post("/predict", json=payload), 422, "validation_error")
    assert error["details"][0]["field"] == "gdp"


def test_extra_field(client, payload):
    error = assert_error(client.post("/predict", json={**payload, "foo": 1}), 422, "validation_error")
    assert error["details"][0]["field"] == "foo"


def test_nan_is_rejected(client, payload):
    response = client.post(
        "/predict",
        content=json.dumps({**payload, "gdp": float("nan")}),
        headers={"Content-Type": "application/json"},
    )
    assert_error(response, 422, "validation_error")


def test_malformed_json(client):
    response = client.post("/predict", content="{bad", headers={"Content-Type": "application/json"})
    error = assert_error(response, 422, "validation_error")
    assert error["details"][0]["field"] == "body"


def test_not_found(client):
    assert_error(client.get("/nope"), 404, "not_found")


def test_method_not_allowed(client):
    assert_error(client.post("/health"), 405, "method_not_allowed")


def test_model_failure_returns_500(client, payload, monkeypatch):
    class BrokenPipeline:
        def predict(self, X):
            raise ValueError("boom")

    monkeypatch.setattr(client.app.state.model_service, "pipeline", BrokenPipeline())
    error = assert_error(client.post("/predict", json=payload), 500, "prediction_failed")
    assert "boom" not in error["message"]  


def test_metrics_endpoint(client, payload):
    client.post("/predict", json=payload)
    text = client.get("/metrics").text
    for name in ("http_requests_total", "predictions_total", "model_info"):
        assert name in text


def test_schema_matches_model_features(client):
    expected = {COLUMN_MAP.get(f, f) for f in PredictionRequest.model_fields}
    assert expected == set(client.app.state.model_service.features)