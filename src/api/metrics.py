import time
from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)
from starlette.responses import Response as StarletteResponse

REQUESTS_TOTAL = Counter(
    "credit_scoring_http_requests_total",
    "Total number of HTTP requests.",
    ["method", "path", "status"],
)

REQUEST_DURATION = Histogram(
    "credit_scoring_http_request_duration_seconds",
    "HTTP request duration in seconds.",
    ["method", "path"],
)

PREDICTIONS_TOTAL = Counter(
    "credit_scoring_predictions_total",
    "Total number of model predictions.",
    ["predicted_class", "model_version", "experiment_variant"],
)

DEFAULT_PROBABILITY = Histogram(
    "credit_scoring_default_probability",
    "Distribution of predicted default probabilities.",
    buckets=(0.1, 0.25, 0.5, 0.75, 0.9, 1.0),
)

MODEL_READY = Gauge(
    "credit_scoring_model_ready",
    "Whether the ONNX model is ready to serve predictions.",
)


def normalize_path(path: str) -> str:
    known_paths = {
        "/health",
        "/ready",
        "/predict",
        "/metrics",
    }
    return path if path in known_paths else "/other"


async def metrics_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[StarletteResponse]],
) -> StarletteResponse:
    path = normalize_path(request.url.path)
    start_time = time.perf_counter()

    try:
        response = await call_next(request)
    except Exception:
        REQUESTS_TOTAL.labels(
            method=request.method,
            path=path,
            status="500",
        ).inc()
        raise

    duration = time.perf_counter() - start_time

    REQUESTS_TOTAL.labels(
        method=request.method,
        path=path,
        status=str(response.status_code),
    ).inc()

    REQUEST_DURATION.labels(
        method=request.method,
        path=path,
    ).observe(duration)

    return response


def record_prediction(result: dict) -> None:
    PREDICTIONS_TOTAL.labels(
        predicted_class=str(result["predicted_class"]),
        model_version=str(result.get("model_version", "unknown")),
        experiment_variant=str(result.get("experiment_variant", "unknown")),
    ).inc()

    DEFAULT_PROBABILITY.observe(float(result["default_probability"]))


def set_model_ready(is_ready: bool) -> None:
    MODEL_READY.set(1 if is_ready else 0)


def metrics_response() -> Response:
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST,
    )
