from unittest.mock import patch

import pandas as pd
from fastapi.testclient import TestClient

from src.api.main import app


def get_valid_payload() -> dict:
    dataframe = pd.read_csv("tests/data/credit_sample.csv")

    return (
        dataframe.drop(columns=["ID", "default.payment.next.month"]).iloc[0].to_dict()
    )


def test_health_endpoint():
    with patch("src.api.main.create_model_service"):
        with TestClient(app) as client:
            response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "credit-scoring-api",
    }


def test_ready_endpoint():
    expected_health = {
        "status": "ready",
        "runtime": "onnxruntime",
        "model_name": "credit-scoring-nn",
        "model_version": "1.0.0",
        "providers": ["CPUExecutionProvider"],
    }

    with patch("src.api.main.create_model_service") as create_model_service:
        model_service = create_model_service.return_value
        model_service.health.return_value = expected_health

        with TestClient(app) as client:
            response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == expected_health
    model_service.health.assert_called_once()


def test_invalid_age_is_rejected():
    payload = get_valid_payload()
    payload["AGE"] = -5

    with patch("src.api.main.create_model_service") as create_model_service:
        model_service = create_model_service.return_value

        with TestClient(app) as client:
            response = client.post(
                "/predict",
                json=payload,
            )

    assert response.status_code == 422
    model_service.predict.assert_not_called()


def test_valid_request_returns_prediction():
    payload = get_valid_payload()

    expected_prediction = {
        "predicted_class": 0,
        "default_probability": 0.25,
        "model_name": "credit-scoring-nn",
        "model_version": "1.0.0",
    }

    with patch("src.api.main.create_model_service") as create_model_service:
        model_service = create_model_service.return_value
        model_service.predict.return_value = expected_prediction

        with TestClient(app) as client:
            response = client.post(
                "/predict",
                json=payload,
            )

    assert response.status_code == 200
    assert response.json() == expected_prediction
    model_service.predict.assert_called_once()
