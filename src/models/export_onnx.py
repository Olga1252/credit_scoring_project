from pathlib import Path

import onnx
import torch

from src.models.neural_network import CreditScoringNN


def export_to_onnx() -> None:
    project_root = Path(__file__).resolve().parents[2]

    checkpoint_path = project_root / "models" / "trained" / "nn_model.pt"
    onnx_path = project_root / "models" / "trained" / "credit_scoring_nn.onnx"

    checkpoint = torch.load(
        checkpoint_path,
        map_location="cpu",
        weights_only=True,
    )

    input_dim = checkpoint["input_dim"]

    model = CreditScoringNN(input_dim=input_dim)
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    example_input = torch.randn(
        1,
        input_dim,
        dtype=torch.float32,
    )

    torch.onnx.export(
        model,
        example_input,
        onnx_path,
        export_params=True,
        opset_version=18,
        do_constant_folding=True,
        input_names=["features"],
        output_names=["logits"],
        dynamic_axes={
            "features": {0: "batch_size"},
            "logits": {0: "batch_size"},
        },
        dynamo=False,
    )

    onnx_model = onnx.load(onnx_path)
    onnx.checker.check_model(onnx_model)

    size_kb = onnx_path.stat().st_size / 1024

    print("ONNX conversion completed successfully.")
    print("Input dimension:", input_dim)
    print("Model path:", onnx_path)
    print(f"Model size: {size_kb:.2f} KB")
    print("ONNX model validation passed.")


if __name__ == "__main__":
    export_to_onnx()
