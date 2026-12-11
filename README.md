# Life Expectancy Prediction API

A machine learning API that predicts life expectancy (in years) using country-level health, economic, and social indicators.

This project brings together machine learning, backend development, containerization, cloud infrastructure, and observability — from model training to deployment on Microsoft Azure.

**Explore the machine learning workflow:** [Life Expectancy Prediction — Kaggle Notebook](https://www.kaggle.com/code/aliaagamal/life-expectancy)

---

## Table of Contents

- [Project Overview](#project-overview)
- [Architecture](#architecture)
  - [Local Architecture](#local-architecture)
  - [Azure Architecture](#azure-architecture)
  - [Request Flow](#request-flow)
- [Screenshots](#screenshots)
- [Machine Learning](#machine-learning)
- [API Endpoints](#api-endpoints)
  - [Example Prediction](#example-prediction)
  - [Error Handling](#error-handling)
- [Logging and Observability](#logging-and-observability)
  - [Structured Logging](#structured-logging)
  - [Prometheus Metrics](#prometheus-metrics)
  - [Grafana Dashboards](#grafana-dashboards)
- [Project Structure](#project-structure)
- [Local Development](#local-development)
  - [Prerequisites](#prerequisites)
  - [Run Locally](#run-locally)
  - [Run with Docker](#run-with-docker)
- [Azure Deployment](#azure-deployment)
  - [Azure Components](#azure-components)
  - [Infrastructure Provisioning](#infrastructure-provisioning)
  - [Infrastructure Teardown](#infrastructure-teardown)
- [Testing](#testing)
- [Model Retraining](#model-retraining)
- [Technology Stack](#technology-stack)
- [Engineering Practices](#engineering-practices)

---

## Project Overview

The application serves a trained regression pipeline through a FastAPI service.

It includes:

- Machine learning model training and artifact management.
- REST API development with FastAPI.
- Request validation using Pydantic.
- Consistent error responses and request ID tracking.
- Structured JSON application logging.
- Prometheus metrics and Grafana dashboards.
- Docker-based local development.
- Azure Container Apps deployment.
- Azure Container Registry for container images.
- Terraform-based infrastructure provisioning.
- Remote Terraform state management.

The same API and monitoring stack can run locally with Docker Compose or as containerized services on Azure.

## Architecture

### Local Architecture

The local environment uses Docker Compose to run the API and monitoring services on a shared Docker network.

```mermaid
flowchart LR
    CLIENT([Client]) -->|HTTP Requests| API

    subgraph DOCKER["Docker Network: lifeexp-net"]
        API["FastAPI API<br/>:8000"]
        PROM["Prometheus<br/>:9090"]
        GRAF["Grafana<br/>:3000"]

        PROM -->|Scrapes /metrics| API
        GRAF -->|PromQL Queries| PROM
    end

    NB["Training Notebook"] --> ART[("Model Artifacts")]
    ART -->|Included in API Image| API

    API --> LOGS["Structured JSON Logs<br/>stdout + app.log"]
```

### Azure Architecture

The application and monitoring components are deployed to Microsoft Azure using Azure Container Apps.

```mermaid
flowchart TB
    CLIENT([Client]) -->|HTTPS| API

    subgraph AZURE["Microsoft Azure"]
        subgraph RG["Resource Group: rg-lifeexp"]
            ACR["Azure Container Registry"]

            subgraph ACA["Container Apps Environment"]
                API["Life Expectancy API"]
                PROM["Prometheus"]
                GRAF["Grafana"]
            end

            STORAGE["Azure Storage Resources"]
        end

        STATE["Terraform Remote State<br/>Storage Account + Blob Container"]
    end

    ACR -->|API Image| API
    ACR -->|Prometheus Image| PROM
    ACR -->|Grafana Image| GRAF

    PROM -->|Scrapes API Metrics| API
    GRAF -->|Queries Prometheus| PROM

    TF["Terraform"] -->|Provisions Infrastructure| RG
    TF -->|Stores State| STATE
```

### Request Flow

Each API request passes through middleware, validation, and the model service.

```mermaid
sequenceDiagram
    participant C as Client
    participant M as Middleware
    participant V as Pydantic Schema
    participant S as Model Service

    C->>M: POST /predict
    M->>M: Generate request_id and start timer
    M->>V: Validate payload

    alt Invalid payload
        V-->>M: Validation error
        M-->>C: 422 validation_error
    else Valid payload
        V->>S: Convert to model input
        S->>S: pipeline.predict()

        alt Prediction fails
            S-->>M: PredictionError
            M-->>C: 500 prediction_failed
        else Prediction succeeds
            S-->>M: Prediction result
            M-->>C: 200 + X-Request-ID
        end
    end

    M->>M: Write structured log and record metrics
```

## Screenshots

### Local Grafana Dashboard

![Local Grafana Dashboard](docs/images/grafana-dashboard.png)

### Azure Grafana Dashboard

![Azure Grafana Dashboard](docs/images/azure-grafana-dashboard.png)

### Prometheus Targets

![Azure Grafana Explore](docs/images/azure-grafana-explore.png)

### Azure API Documentation

![Azure API Swagger](docs/images/azure-api-swagger.png)

### API Health Check

![Azure API Health](docs/images/azure-api-health.png)

### Azure Container Apps

![Azure Container Apps](docs/images/azure-container-apps.png)

## Machine Learning

The machine learning workflow is implemented in the Kaggle notebook:

**[Life Expectancy Prediction — Kaggle](https://www.kaggle.com/code/aliaagamal/life-expectancy)**

The notebook covers:

- Exploratory Data Analysis (EDA).
- Data preprocessing.
- Model comparison and evaluation.
- Regression model training.
- Exporting the selected pipeline and model metadata.

The trained model is exported to the `artifacts/` directory:

```text
artifacts/
├── life_expectancy_pipeline.joblib
└── metadata.json
```

The API loads the exported pipeline at startup and uses it to generate predictions.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Application health check |
| GET | `/model-info` | Model name, version, features, and metadata |
| POST | `/predict` | Predict life expectancy |
| GET | `/metrics` | Expose Prometheus metrics |

### Example Prediction

Send a prediction request:

```bash
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d @tests/sample_payload.json
```

Example response:

```json
{
  "predicted_life_expectancy": 64.87,
  "unit": "years",
  "model_name": "GradientBoosting",
  "model_version": "1.0.0"
}
```

### Error Handling

The API uses a consistent error response structure.

```json
{
  "error": {
    "code": "validation_error",
    "message": "Invalid request payload",
    "details": [
      {
        "field": "polio",
        "message": "Invalid value",
        "type": "less_than_equal"
      }
    ],
    "request_id": "unique-request-id"
  }
}
```

Supported error categories:

| Error Code | HTTP Status | Description |
|---|---:|---|
| `validation_error` | 422 | Invalid request payload |
| `not_found` | 404 | Endpoint not found |
| `method_not_allowed` | 405 | Unsupported HTTP method |
| `prediction_failed` | 500 | Prediction processing failure |
| `internal_error` | 500 | Unexpected application error |

Every request receives a unique request ID, which is included in the `X-Request-ID` response header and application logs.

## Logging and Observability

### Structured Logging

The application uses structured JSON logging.

Logs are written to:

- Standard output (`stdout`).
- `logs/app.log` with log rotation when file logging is enabled.

Each log entry includes a request ID to support request tracing and troubleshooting.

Configuration:

| Variable | Purpose |
|---|---|
| `LOG_LEVEL` | Controls the logging level |
| `LOG_FILE` | Configures the log file path; empty means stdout only |

### Prometheus Metrics

Prometheus collects application metrics through the `/metrics` endpoint.

Key metrics include:

| Metric | Purpose |
|---|---|
| `http_requests_total` | Total HTTP requests |
| `http_request_duration_seconds` | HTTP request duration |
| `predicted_life_expectancy_years` | Prediction distribution |
| `prediction_failures_total` | Failed prediction count |
| `model_info` | Model metadata |

Prometheus is configured to scrape the API every 15 seconds.

### Grafana Dashboards

Grafana uses Prometheus as its data source.

The dashboards provide visibility into:

- API request rate.
- HTTP error ratio.
- Request latency.
- Prediction failures.
- Prediction-related metrics.

Separate provisioning configurations are maintained for local Docker and Azure deployments.

## Project Structure

```text
life-expectancy-api/
├── app/
│   ├── config.py
│   ├── errors.py
│   ├── logging_config.py
│   ├── main.py
│   ├── metrics.py
│   ├── middleware.py
│   ├── model_service.py
│   └── schemas.py
│
├── artifacts/
│   ├── life_expectancy_pipeline.joblib
│   └── metadata.json
│
├── docker/
│   ├── api/
│   │   └── Dockerfile
│   └── azure/
│       ├── grafana/
│       │   └── Dockerfile
│       └── prometheus/
│           └── Dockerfile
│
├── docs/
│   └── images/
│
├── infra/
│   ├── container-apps.tf
│   ├── environment.tf
│   ├── grafana.tf
│   ├── main.tf
│   ├── outputs.tf
│   ├── prometheus.tf
│   ├── providers.tf
│   ├── registry.tf
│   ├── storage.tf
│   ├── variables.tf
│   └── scripts/
│       ├── bootstrap-tfstate.sh
│       └── teardown-azure.sh
│
├── monitoring/
│   ├── azure/
│   │   ├── grafana/
│   │   │   ├── dashboards/
│   │   │   └── provisioning/
│   │   └── prometheus/
│   ├── grafana/
│   │   ├── dashboards/
│   │   └── provisioning/
│   ├── prometheus/
│   └── docker-compose.yml
│
├── notebooks/
│   └── life_expectancy.ipynb
│
├── tests/
│   ├── conftest.py
│   ├── sample_payload.json
│   └── test_api.py
│
├── Makefile
├── requirements.txt
└── requirements-dev.txt
```

## Local Development

### Prerequisites

- Python 3.12
- Docker Engine or Docker Desktop
- Docker Compose

### Run Locally

Create and activate a virtual environment:

```bash
python -m venv .venv

source .venv/bin/activate
```

Install dependencies:

```bash
make install
```

Start the API:

```bash
make run
```

Open the API documentation:

[http://localhost:8000/docs](http://localhost:8000/docs)

### Run with Docker

Build and start the API and monitoring stack:

```bash
make up
```

Stop the services:

```bash
make down
```

Local service URLs:

| Service | URL |
|---|---|
| API Documentation | [http://localhost:8000/docs](http://localhost:8000/docs) |
| Prometheus | [http://localhost:9090](http://localhost:9090) |
| Grafana | [http://localhost:3000](http://localhost:3000) |

Default local Grafana credentials:

```text
Username: admin
Password: admin
```

Override the default password using `GRAFANA_ADMIN_PASSWORD`.

Run the following command to see all available Makefile commands:

```bash
make help
```

## Azure Deployment

The cloud infrastructure is provisioned using Terraform and runs on Microsoft Azure.

### Azure Components

| Component | Purpose |
|---|---|
| Azure Resource Group | Groups application resources |
| Azure Container Registry | Stores application and monitoring images |
| Azure Container Apps Environment | Hosts the containerized services |
| API Container App | Serves prediction requests |
| Prometheus Container App | Collects application metrics |
| Grafana Container App | Visualizes monitoring data |
| Azure Storage Resources | Supports the configured infrastructure |
| Terraform Remote State | Stores Terraform state remotely |

### Infrastructure Provisioning

Terraform configuration is maintained under `infra/`.

The configuration is separated into dedicated files for:

- Container Apps.
- Container Apps Environment.
- Container Registry.
- Prometheus.
- Grafana.
- Storage.
- Providers and variables.

#### Bootstrap Terraform Remote State

From the repository root:

```bash
./infra/scripts/bootstrap-tfstate.sh
```

Initialize Terraform:

```bash
cd infra

terraform init
```

Review the execution plan:

```bash
terraform plan
```

Apply the infrastructure:

```bash
terraform apply
```

Configure the required Azure subscription, credentials, backend settings, and Terraform variables before deployment.

Do not commit secrets, local Terraform state files, or sensitive variable values.

### Infrastructure Teardown

A teardown script is available to remove the deployed Azure infrastructure:

```text
infra/scripts/teardown-azure.sh
```

Run it from the repository root:

```bash
./infra/scripts/teardown-azure.sh
```

The script:

1. Checks Azure CLI, Terraform, and Azure authentication.
2. Initializes Terraform using the remote backend.
3. Destroys Terraform-managed application infrastructure.
4. Deletes the application Resource Group.
5. Deletes the Terraform state Resource Group.
6. Cleans local Terraform working data.

**Warning:** Teardown permanently deletes the deployed Azure resources, container registry and images, storage resources, and remote Terraform state. Review the subscription and resource group names before confirming.

## Testing

Run the test suite:

```bash
make test
```

The test suite covers API behavior, validation, error handling, and prediction functionality.

## Model Retraining

The model can be retrained using the Kaggle notebook.

1. Open [Life Expectancy Prediction on Kaggle](https://www.kaggle.com/code/aliaagamal/life-expectancy).
2. Run the notebook.
3. Export the trained pipeline and `metadata.json`.
4. Replace the existing files under `artifacts/`.
5. Update dependency pins if the model's library versions have changed.
6. Run the tests and rebuild the Docker image.

```bash
make test

make docker-build

make up
```

## Technology Stack

| Area | Technologies |
|---|---|
| Programming Language | Python |
| API Framework | FastAPI, Uvicorn |
| Data Validation | Pydantic |
| Machine Learning | Scikit-learn, Joblib |
| Testing | Pytest |
| Containerization | Docker, Docker Compose |
| Monitoring | Prometheus |
| Visualization | Grafana |
| Cloud Platform | Microsoft Azure |
| Container Platform | Azure Container Apps |
| Container Registry | Azure Container Registry |
| Infrastructure as Code | Terraform |
| Version Control | Git, GitHub |

## Engineering Practices

- Separation of application, model, and infrastructure concerns.
- Input validation and consistent error handling.
- Request correlation using unique request IDs.
- Structured application logging.
- Metrics-driven monitoring and visualization.
- Containerized application and monitoring services.
- Infrastructure provisioning through Terraform.
- Remote Terraform state management.
- Automated testing during development.
- Separate local and cloud monitoring configurations.

---

**Project Focus:** Machine Learning Deployment, Backend Engineering, Cloud Infrastructure, Infrastructure as Code, and Observability.