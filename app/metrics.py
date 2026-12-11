from prometheus_client import Counter, Gauge, Histogram

REQUESTS_TOTAL = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "path", "status_code"],
)

REQUEST_DURATION = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "path"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5),
)

PREDICTIONS_TOTAL = Counter(
    "predictions_total",
    "Successful predictions",
    ["development_status"],
)

PREDICTED_VALUE = Histogram(
    "predicted_life_expectancy_years",
    "Distribution of predicted life expectancy (years)",
    buckets=(40, 50, 55, 60, 65, 70, 75, 80, 85, 90),
)

PREDICTION_FAILURES = Counter(
    "prediction_failures_total",
    "Predictions that failed inside the model",
)

MODEL_INFO = Gauge(
    "model_info",
    "Loaded model (value is always 1)",
    ["model_name", "model_version"],
)