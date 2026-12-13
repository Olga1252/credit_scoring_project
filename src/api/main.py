import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from src.api.metrics import (
    metrics_middleware,
    metrics_response,
    record_prediction,
    set_model_ready,
)
from src.api.model_service import ONNXModelService
from src.api.schemas import ClientFeatures


def create_model_service() -> ONNXModelService:
    project_root = Path(__file__).resolve().parents[2]

    model_dir = Path(
        os.getenv(
            "MODEL_DIR",
            str(project_root / "models" / "trained"),
        )
    )

    return ONNXModelService(
        model_path=model_dir / "credit_scoring_nn.onnx",
        preprocessor_path=model_dir / "nn_preprocessor.joblib",
        metadata_path=model_dir / "nn_metadata.json",
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.model_service = create_model_service()
    set_model_ready(True)

    try:
        yield
    finally:
        set_model_ready(False)
        del app.state.model_service


app = FastAPI(
    title="Credit Scoring ONNX API",
    version="1.0.0",
    description=("Production API for credit default probability prediction."),
    lifespan=lifespan,
)

cors_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ALLOW_ORIGINS",
        "http://localhost:8080",
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

app.middleware("http")(metrics_middleware)


@app.get("/health")
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "credit-scoring-api",
    }


@app.get("/ready")
def ready(request: Request):
    model_service = request.app.state.model_service
    return model_service.health()


@app.get("/metrics", include_in_schema=False)
def metrics() -> Response:
    return metrics_response()


@app.post("/predict")
def predict(
    client: ClientFeatures,
    request: Request,
):
    model_service = request.app.state.model_service
    result = model_service.predict(client.model_dump())

    record_prediction(result)

    return result
