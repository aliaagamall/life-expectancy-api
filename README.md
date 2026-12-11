# Life Expectancy API

A FastAPI service that predicts life expectancy (years) from WHO-style country indicators.
The model is trained in a notebook, and the API serves it with validation, structured logs,
Prometheus metrics and a Grafana dashboard, all runnable with Docker.

![Grafana dashboard](docs/images/grafana-dashboard.png)

## Architecture

```mermaid
flowchart LR
    subgraph Training["Training"]
        NB["notebooks/life_expectancy.ipynb"] --> ART[("artifacts/<br/>pipeline.joblib + metadata.json")]
    end

    subgraph Docker["Docker network: lifeexp-net"]
        API["FastAPI container<br/>:8000"]
        PROM["Prometheus<br/>:9090"]
        GRAF["Grafana<br/>:3000"]
    end

    ART -->|copied into image| API
    CLIENT(["Client"]) -->|POST /predict| API
    PROM -->|scrape /metrics every 15s| API
    GRAF -->|PromQL queries| PROM
    API -->|JSON logs| LOGS["stdout + logs/app.log"]
```

## Request flow

```mermaid
sequenceDiagram
    participant C as Client
    participant M as Middleware
    participant V as Pydantic schema
    participant S as ModelService

    C->>M: POST /predict
    M->>M: set request_id, start timer
    M->>V: validate payload
    alt invalid payload
        V-->>M: RequestValidationError
        M-->>C: 422 validation_error
    else valid payload
        V->>S: to_model_input()
        S->>S: pipeline.predict()
        alt model fails
            S-->>M: PredictionError
            M-->>C: 500 prediction_failed
        else success
            S-->>M: prediction
            M-->>C: 200 + X-Request-ID
        end
    end
    M->>M: write JSON log, record metrics
```

## Project structure

```
app/            FastAPI app (schemas, model service, errors, logging, metrics)
artifacts/      Trained pipeline + metadata (exported from the notebook)
notebooks/      EDA, model comparison and training (run on Colab)
tests/          pytest suite
docker/api/     API Dockerfile
monitoring/     Prometheus + Grafana (docker compose, configs, dashboard)
```

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
make install
make run            # http://localhost:8000/docs
make test
```

## With Docker

```bash
make up             # builds + runs the API, then Prometheus and Grafana
make down
```

| Service    | URL                          |
|------------|------------------------------|
| API docs   | http://localhost:8000/docs   |
| Prometheus | http://localhost:9090        |
| Grafana    | http://localhost:3000 (admin / admin, override with `GRAFANA_ADMIN_PASSWORD`) |

Run `make help` for all commands.

## Endpoints

| Method | Path          | Description                       |
|--------|---------------|-----------------------------------|
| GET    | `/health`     | Liveness check                    |
| GET    | `/model-info` | Model name, version, features, metrics |
| POST   | `/predict`    | Predict life expectancy           |
| GET    | `/metrics`    | Prometheus metrics                |

```bash
curl -X POST localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d @tests/sample_payload.json
```

```json
{"predicted_life_expectancy": 64.87, "unit": "years", "model_name": "GradientBoosting", "model_version": "1.0.0"}
```

## Errors

Every error has the same shape and carries the request id (also returned in the `X-Request-ID` header):

```json
{"error": {"code": "validation_error", "message": "Invalid request payload",
           "details": [{"field": "polio", "message": "...", "type": "less_than_equal"}],
           "request_id": "..."}}
```

Codes: `validation_error` (422), `not_found` (404), `method_not_allowed` (405),
`prediction_failed` (500), `internal_error` (500).

## Logging

JSON logs, one object per line, written to stdout and to `logs/app.log` (rotating).
Every line includes `request_id`. Configure with `LOG_LEVEL` and `LOG_FILE` (empty = stdout only).

## Metrics

`http_requests_total`, `http_request_duration_seconds`, `predictions_total`,
`predicted_life_expectancy_years`, `prediction_failures_total`, `model_info`.

The API must run with a single worker; multiple workers would need Prometheus multiprocess mode.

## Retraining the model

```mermaid
flowchart TD
    A["Run notebook on Colab<br/>(Run all)"] --> B["Download artifacts.zip"]
    B --> C["Extract into artifacts/"]
    C --> D{"Library versions<br/>changed?"}
    D -->|yes| E["Regenerate pins in requirements.txt<br/>from metadata.json"]
    D -->|no| F["make test"]
    E --> F
    F --> G["make docker-build"]
    G --> H["make up"]
```

1. Run `notebooks/life_expectancy.ipynb` on Colab (Run all).
2. Download `artifacts.zip` and extract it into `artifacts/`.
3. If the library versions changed, regenerate the pins in `requirements.txt` from `artifacts/metadata.json`.
4. `make test && make docker-build`.