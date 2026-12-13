import json
from pathlib import Path

import joblib
import numpy as np
import onnx
import onnxruntime as ort
import pandas as pd
import torch
from onnxruntime.quantization import (
    QuantType,
    quantize_dynamic,
)
from sklearn.metrics import (
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

from src.features.build_features import feature_engineering

TARGET = "default.payment.next.month"


def sigmoid(values: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-values))


def calculate_metrics(
    target: np.ndarray,
    probabilities: np.ndarray,
    threshold: float,
) -> dict:
    predictions = (probabilities >= threshold).astype(int)

    return {
        "roc_auc": float(roc_auc_score(target, probabilities)),
        "precision": float(
            precision_score(
                target,
                predictions,
                zero_division=0,
            )
        ),
        "recall": float(
            recall_score(
                target,
                predictions,
                zero_division=0,
            )
        ),
        "f1": float(
            f1_score(
                target,
                predictions,
                zero_division=0,
            )
        ),
    }


def quantize_model() -> None:
    project_root = Path(__file__).resolve().parents[2]

    model_dir = project_root / "models" / "trained"
    report_dir = project_root / "reports" / "figures"
    report_dir.mkdir(parents=True, exist_ok=True)

    original_path = model_dir / "credit_scoring_nn.onnx"
    quantized_path = model_dir / "credit_scoring_nn_int8.onnx"

    quantize_dynamic(
        model_input=str(original_path),
        model_output=str(quantized_path),
        weight_type=QuantType.QInt8,
        per_channel=True,
    )

    quantized_model = onnx.load(quantized_path)
    onnx.checker.check_model(quantized_model)

    checkpoint = torch.load(
        model_dir / "nn_model.pt",
        map_location="cpu",
        weights_only=True,
    )
    scaler = joblib.load(model_dir / "nn_preprocessor.joblib")

    test_df = pd.read_csv(project_root / "data" / "processed" / "test_data.csv")

    target = test_df[TARGET].to_numpy()

    features = feature_engineering(test_df.drop(columns=["ID", TARGET]))
    features = features[checkpoint["feature_names"]]

    transformed_features = scaler.transform(features).astype(np.float32)

    original_session = ort.InferenceSession(
        str(original_path),
        providers=["CPUExecutionProvider"],
    )
    quantized_session = ort.InferenceSession(
        str(quantized_path),
        providers=["CPUExecutionProvider"],
    )

    original_logits = original_session.run(
        ["logits"],
        {"features": transformed_features},
    )[0].reshape(-1)

    quantized_logits = quantized_session.run(
        ["logits"],
        {"features": transformed_features},
    )[0].reshape(-1)

    original_probabilities = sigmoid(original_logits)
    quantized_probabilities = sigmoid(quantized_logits)

    threshold = checkpoint["decision_threshold"]

    original_metrics = calculate_metrics(
        target,
        original_probabilities,
        threshold,
    )
    quantized_metrics = calculate_metrics(
        target,
        quantized_probabilities,
        threshold,
    )

    original_classes = (original_probabilities >= threshold).astype(int)
    quantized_classes = (quantized_probabilities >= threshold).astype(int)

    original_size = original_path.stat().st_size
    quantized_size = quantized_path.stat().st_size

    report = {
        "original_size_kb": original_size / 1024,
        "quantized_size_kb": quantized_size / 1024,
        "size_reduction_percent": (
            (original_size - quantized_size) / original_size * 100
        ),
        "class_agreement": float(np.mean(original_classes == quantized_classes)),
        "original_metrics": original_metrics,
        "quantized_metrics": quantized_metrics,
        "metric_changes": {
            metric: (quantized_metrics[metric] - original_metrics[metric])
            for metric in original_metrics
        },
    }

    report_path = report_dir / "quantization_report.json"

    with open(
        report_path,
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(report, file, indent=4)

    print("Quantization completed successfully.")
    print(f"Original size: {original_size / 1024:.2f} KB")
    print(f"Quantized size: {quantized_size / 1024:.2f} KB")
    print(
        "Size reduction:",
        f"{report['size_reduction_percent']:.2f}%",
    )
    print(
        "Class agreement:",
        f"{report['class_agreement']:.2%}",
    )

    print("\nOriginal metrics:")

    for name, value in original_metrics.items():
        print(f"{name}: {value:.4f}")

    print("\nQuantized metrics:")

    for name, value in quantized_metrics.items():
        print(f"{name}: {value:.4f}")

    print("\nReport saved to:", report_path)


if __name__ == "__main__":
    quantize_model()
