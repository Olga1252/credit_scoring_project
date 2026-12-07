import json
from pathlib import Path

import torch


def export_metadata() -> None:
    project_root = Path(__file__).resolve().parents[2]
    model_dir = project_root / "models" / "trained"

    checkpoint_path = model_dir / "nn_model.pt"
    metadata_path = model_dir / "nn_metadata.json"

    checkpoint = torch.load(
        checkpoint_path,
        map_location="cpu",
        weights_only=True,
    )

    metadata = {
        "model_name": "credit-scoring-nn",
        "model_version": "1.0.0",
        "runtime": "onnxruntime",
        "input_dim": checkpoint["input_dim"],
        "feature_names": checkpoint["feature_names"],
        "decision_threshold": checkpoint["decision_threshold"],
    }

    with open(
        metadata_path,
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(metadata, file, indent=4)

    print("Metadata exported successfully.")
    print("Path:", metadata_path)
    print("Input dimension:", metadata["input_dim"])
    print(
        "Number of features:",
        len(metadata["feature_names"]),
    )
    print(
        "Decision threshold:",
        metadata["decision_threshold"],
    )


if __name__ == "__main__":
    export_metadata()
