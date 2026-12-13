import json
from pathlib import Path

import joblib
import numpy as np
import onnxruntime as ort
import pandas as pd
import torch

from src.features.build_features import feature_engineering
from src.models.neural_network import CreditScoringNN

TARGET = "default.payment.next.month"


def sigmoid(values: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-values))


def validate_conversion() -> None:
    project_root = Path(__file__).resolve().parents[2]

    model_dir = project_root / "models" / "trained"
    report_dir = project_root / "reports" / "figures"
    report_dir.mkdir(parents=True, exist_ok=True)

    checkpoint_path = model_dir / "nn_model.pt"
    preprocessor_path = model_dir / "nn_preprocessor.joblib"
    onnx_path = model_dir / "credit_scoring_nn.onnx"
    test_path = project_root / "data" / "processed" / "test_data.csv"

    checkpoint = torch.load(
        checkpoint_path,
        map_location="cpu",
        weights_only=True,
    )

    model = CreditScoringNN(input_dim=checkpoint["input_dim"])
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    scaler = joblib.load(preprocessor_path)

    test_df = pd.read_csv(test_path)
    features = feature_engineering(test_df.drop(columns=["ID", TARGET]))

    features = features[checkpoint["feature_names"]]

    transformed_features = scaler.transform(features).astype(np.float32)

    with torch.inference_mode():
        pytorch_logits = model(torch.from_numpy(transformed_features)).numpy()

    session = ort.InferenceSession(
        str(onnx_path),
        providers=["CPUExecutionProvider"],
    )

    onnx_logits = session.run(
        ["logits"],
        {"features": transformed_features},
    )[
        0
    ].reshape(-1)

    pytorch_probabilities = sigmoid(pytorch_logits)
    onnx_probabilities = sigmoid(onnx_logits)

    threshold = checkpoint["decision_threshold"]

    pytorch_classes = (pytorch_probabilities >= threshold).astype(int)
    onnx_classes = (onnx_probabilities >= threshold).astype(int)

    max_logit_difference = float(np.max(np.abs(pytorch_logits - onnx_logits)))
    mean_probability_difference = float(
        np.mean(np.abs(pytorch_probabilities - onnx_probabilities))
    )
    class_agreement = float(np.mean(pytorch_classes == onnx_classes))

    np.testing.assert_allclose(
        pytorch_logits,
        onnx_logits,
        rtol=1e-5,
        atol=1e-5,
    )

    if class_agreement != 1.0:
        raise AssertionError("PyTorch and ONNX predicted different classes.")

    results = {
        "samples_checked": len(transformed_features),
        "max_absolute_logit_difference": (max_logit_difference),
        "mean_probability_difference": (mean_probability_difference),
        "class_agreement": class_agreement,
        "validation_passed": True,
    }

    report_path = report_dir / "onnx_validation.json"

    with open(
        report_path,
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(results, file, indent=4)

    print("ONNX conversion validation passed.")
    print("Samples checked:", len(transformed_features))
    print(
        "Maximum logit difference:",
        f"{max_logit_difference:.10f}",
    )
    print(
        "Mean probability difference:",
        f"{mean_probability_difference:.10f}",
    )
    print(
        "Class agreement:",
        f"{class_agreement:.2%}",
    )
    print("Report saved to:", report_path)


if __name__ == "__main__":
    validate_conversion()
