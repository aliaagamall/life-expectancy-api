# Life Expectancy Prediction API

A machine learning API that predicts life expectancy (in years) using country-level health, economic, and social indicators.

The project covers the complete workflow: model training, API development, containerization, monitoring, and cloud deployment on Microsoft Azure using Terraform.

## Overview

The trained machine learning pipeline is served through a FastAPI application with:

- Input validation using Pydantic.
- Consistent API error responses.
- Request tracing using unique request IDs.
- Structured JSON logging.
- Prometheus metrics for API and prediction monitoring.
- Grafana dashboards for observability.
- Docker-based local development.
- Infrastructure as Code using Terraform.
- Azure deployment using Azure Container Apps and Azure Container Registry.

## Architecture

### Application and Monitoring Architecture

```mermaid
flowchart LR
    CLIENT([Client]) --> API[FastAPI Application]

    subgraph Docker["Local Docker Environment"]
        API
        PROM[Prometheus]
        GRAF[Grafana]
        PROM -->|Scrapes metrics| API
        GRAF -->|PromQL| PROM
    end

    NB[Training Notebook] --> ART[(Model Artifacts)]
    ART -->|Included in Docker Image| API

    API --> LOGS[Structured JSON Logs]
```

### Azure Deployment Architecture

The application and monitoring stack are deployed to Azure Container Apps.

```mermaid
flowchart TB
    CLIENT([Client]) --> API

    subgraph Azure["Microsoft Azure"]
        subgraph RG["Resource Group"]
            ACR[Azure Container Registry]

            subgraph ACA["Azure Container Apps Environment"]
                API[Life Expectancy API]
                PROM[Prometheus]
                GRAF[Grafana]
            end

            STORAGE[Azure Storage]
        end

        TFSTATE[Terraform Remote State]
    end

    ACR -->|Container Images| API
    ACR -->|Container Images| PROM
    ACR -->|Container Images| GRAF

    PROM -->|Scrapes API Metrics| API
    GRAF -->|Queries Prometheus| PROM

    API -->|JSON Logs| LOGS[Container Logs]
    TERRAFORM[Terraform] -->|Provisions Infrastructure| RG
    TERRAFORM --> TFSTATE
```

## Live Deployment

The application is deployed on Microsoft Azure.

| Component | URL |
|---|---|
| API | [Life Expectancy API](https://ca-lifeexp-api.bluehill-ae490aaf.germanywestcentral.azurecontainerapps.io) |
| API Documentation | [Swagger UI](https://ca-lifeexp-api.bluehill-ae490aaf.germanywestcentral.azurecontainerapps.io/docs) |
| Health Check | [API Health](https://ca-lifeexp-api.bluehill-ae490aaf.germanywestcentral.azurecontainerapps.io/health) |
| Grafana | [Grafana Dashboard](https://ca-lifeexp-grafana.bluehill-ae490aaf.germanywestcentral.azurecontainerapps.io) |

Prometheus runs as an internal Container App and is accessed by Grafana through the Azure Container Apps environment.

## Screenshots

### Local Monitoring Dashboard

![Local Grafana Dashboard](docs/images/grafana-dashboard.png)

### Azure Monitoring Dashboard

![Azure Grafana Dashboard](docs/images/azure-grafana-dashboard.png)

### Prometheus Targets in Grafana Explore

![Azure Grafana Explore](docs/images/azure-grafana-explore.png)

### Azure API Documentation

![Azure API Swagger](docs/images/azure-api-swagger.png)

### API Health Check

![Azure API Health](docs/images/azure-api-health.png)

### Azure Container Apps

![Azure Container Apps](docs/images/azure-container-apps.png)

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
├── artifacts/
│   ├── life_expectancy_pipeline.joblib
│   └── metadata.json
├── docker/
│   ├── api/
│   └── azure/
│       ├── grafana/
│       └── prometheus/
├── docs/
│   └── images/
├── infra/
│   ├── container-apps.tf
│   ├── environment.tf
│   ├── grafana.tf
│   ├── main.tf
│   ├── prometheus.tf
│   ├── providers.tf
│   ├── registry.tf
│   ├── storage.tf
│   └── scripts/
├── monitoring/
│   ├── azure/
│   │   ├── grafana/
│   │   └── prometheus/
│   ├── grafana/
│   ├── prometheus/
│   └── docker-compose.yml
├── notebooks/
│   └── life_expectancy.ipynb
├── tests/
├── Makefile
├── requirements.txt
└── requirements-dev.txt
```

## Machine Learning

The model development workflow is implemented in `notebooks/life_expectancy.ipynb`.

It includes:

- Exploratory Data Analysis.
- Data preprocessing.
- Model comparison and evaluation.
- Training the selected regression pipeline.
- Exporting the trained pipeline and metadata.

The exported artifacts are stored in `artifacts/` and loaded by the API at runtime.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Application health check |
| GET | `/model-info` | Model information and metadata |
| POST | `/predict` | Generate a life expectancy prediction |
| GET | `/metrics` | Expose Prometheus metrics |

### Example Prediction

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

## Error Handling

The API uses a consistent error response structure.

```json
{
  "error": {
    "code": "validation_error",
    "message": "Invalid request payload",
    "details": [],
    "request_id": "unique-request-id"
  }
}
```

Supported error categories include:

- `validation_error` — 422
- `not_found` — 404
- `method_not_allowed` — 405
- `prediction_failed` — 500
- `internal_error` — 500

Every request is assigned a unique request ID, which is included in the response header and structured logs.

## Logging and Observability

### Structured Logging

Application logs are emitted as JSON and written to stdout and, when enabled, to a rotating log file.

Each log entry includes a request ID to support request tracing and troubleshooting.

Configuration:

- `LOG_LEVEL`
- `LOG_FILE`

### Prometheus Metrics

The API exposes metrics for monitoring request behavior and prediction performance, including:

- `http_requests_total`
- `http_request_duration_seconds`
- `predicted_life_expectancy_years`
- `prediction_failures_total`
- `model_info`

Prometheus scrapes the API metrics endpoint every 15 seconds.

### Grafana

Grafana uses Prometheus as its data source and provides dashboards for monitoring:

- API request rate.
- HTTP error ratio.
- Request latency.
- Prediction failures.
- Prediction-related metrics.

The same monitoring stack is available locally and in the Azure deployment.

## Local Development

### Prerequisites

- Python 3.12
- Docker Engine or Docker Desktop
- Docker Compose

### Run the API Locally

```bash
python -m venv .venv

source .venv/bin/activate

make install

make run
```

API documentation:

[http://localhost:8000/docs](http://localhost:8000/docs)

### Run with Docker Compose

Start the API and monitoring services:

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
| API Swagger | http://localhost:8000/docs |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 |

Grafana's default local credentials are `admin / admin`. Override the password using `GRAFANA_ADMIN_PASSWORD`.

Run `make help` to see the available Makefile commands.

## Azure Infrastructure

The cloud infrastructure is managed using Terraform.

### Azure Components

- Azure Resource Group.
- Azure Container Registry (ACR).
- Azure Container Apps Environment.
- API Container App.
- Prometheus Container App.
- Grafana Container App.
- Azure Storage resources.
- Remote Terraform state storage.

### Infrastructure as Code

Terraform configuration is organized under `infra/`.

The configuration separates infrastructure components into dedicated files for container apps, registry, storage, monitoring, providers, and environment configuration.

Terraform remote state is initialized using the bootstrap script:

```bash
cd infra

./scripts/bootstrap-tfstate.sh

terraform init

terraform plan

terraform apply
```

After deployment, Terraform outputs provide the relevant resource information.

**Important:** Configure the required Azure credentials, subscription, backend settings, and Terraform variables before running the deployment commands. Do not commit secrets or local state files.

### Teardown

A teardown script is available at:

```text
infra/scripts/teardown-azure.sh
```

Run it from the repository root:

```bash
./infra/scripts/teardown-azure.sh
```

It destroys the Terraform-managed infrastructure and removes the remote state resource group after a successful destroy.

**Warning:** This operation permanently deletes the deployed Azure resources, container registry images, storage resources, and Terraform remote state.

## Testing

Run the test suite:

```bash
make test
```

The tests cover API behavior, request validation, error handling, and prediction-related functionality.

## Retraining the Model

1. Run `notebooks/life_expectancy.ipynb` in Google Colab.
2. Export the trained pipeline and `metadata.json`.
3. Replace the files in `artifacts/`.
4. Update dependency pins if the exported model requires different library versions.
5. Run the tests and rebuild the Docker image.

```bash
make test

make docker-build

make up
```

## Technical Stack

| Area | Technologies |
|---|---|
| Language | Python |
| API | FastAPI, Uvicorn |
| Validation | Pydantic |
| Machine Learning | Scikit-learn, Joblib |
| Testing | Pytest |
| Containerization | Docker, Docker Compose |
| Monitoring | Prometheus |
| Visualization | Grafana |
| Cloud | Microsoft Azure |
| Container Platform | Azure Container Apps |
| Container Registry | Azure Container Registry |
| Infrastructure as Code | Terraform |
| Version Control | Git, GitHub |

## Key Engineering Practices

- Separation of application, model, and infrastructure concerns.
- Input validation and consistent error handling.
- Request correlation through unique request IDs.
- Structured application logging.
- Metrics-driven monitoring and visualization.
- Containerized application and monitoring services.
- Infrastructure provisioning through Terraform.
- Remote Terraform state management.
- Automated testing before rebuilding and deployment.

---

**Project:** Life Expectancy Prediction API  
**Focus:** Machine Learning Deployment, Cloud Engineering, Infrastructure as Code, and Observability