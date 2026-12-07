import json
import os
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import onnxruntime as ort
import pandas as pd

from src.features.build_features import feature_engineering


class ONNXModelService:
    """Production inference service based on ONNX Runtime."""

    def __init__(
        self,
        model_path: Path,
        preprocessor_path: Path,
        metadata_path: Path,
    ) -> None:
        self._validate_file(model_path)
        self._validate_file(preprocessor_path)
        self._validate_file(metadata_path)

        with open(
            metadata_path,
            encoding="utf-8",
        ) as file:
            self.metadata = json.load(file)

        self.preprocessor = joblib.load(preprocessor_path)

        session_options = ort.SessionOptions()
        session_options.intra_op_num_threads = int(
            os.getenv("ORT_INTRA_OP_NUM_THREADS", "2")
        )
        session_options.inter_op_num_threads = 1

        self.session = ort.InferenceSession(
            str(model_path),
            sess_options=session_options,
            providers=["CPUExecutionProvider"],
        )

        self.input_name = self.session.get_inputs()[0].name
        self.output_name = self.session.get_outputs()[0].name

        self.feature_names = self.metadata["feature_names"]
        self.input_dim = int(self.metadata["input_dim"])
        self.threshold = float(self.metadata["decision_threshold"])
        self.model_name = self.metadata["model_name"]
        self.model_version = self.metadata["model_version"]

    @staticmethod
    def _validate_file(path: Path) -> None:
        if not path.is_file():
            raise FileNotFoundError(f"Required model artifact was not found: {path}")

    def predict(
        self,
        client_features: dict[str, Any],
    ) -> dict[str, Any]:
        data = pd.DataFrame([client_features])
        engineered = feature_engineering(data)
        engineered = engineered[self.feature_names]

        transformed = self.preprocessor.transform(engineered).astype(np.float32)

        if transformed.shape[1] != self.input_dim:
            raise ValueError(
                "Unexpected model input dimension: "
                f"{transformed.shape[1]}, "
                f"expected {self.input_dim}."
            )

        logits = self.session.run(
            [self.output_name],
            {self.input_name: transformed},
        )[
            0
        ].reshape(-1)

        logit = float(np.clip(logits[0], -50, 50))
        probability = float(1.0 / (1.0 + np.exp(-logit)))
        predicted_class = int(probability >= self.threshold)

        return {
            "predicted_class": predicted_class,
            "default_probability": probability,
            "model_name": self.model_name,
            "model_version": self.model_version,
        }

    def health(self) -> dict[str, Any]:
        return {
            "status": "ready",
            "runtime": "onnxruntime",
            "model_name": self.model_name,
            "model_version": self.model_version,
            "providers": self.session.get_providers(),
        }
