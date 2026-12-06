import platform
import time
from pathlib import Path

import joblib
import numpy as np
import onnxruntime as ort
import pandas as pd
import torch

from src.features.build_features import feature_engineering
from src.models.neural_network import CreditScoringNN

TARGET = "default.payment.next.month"
BATCH_SIZES = [1, 32, 256, 1024]
THREAD_CONFIGURATIONS = [1, 2, 4]
WARMUP_RUNS = 30


def measure_latency(
    inference_function,
    batch_size: int,
    iterations: int,
) -> dict:
    for _ in range(WARMUP_RUNS):
        inference_function()

    latencies = []

    for _ in range(iterations):
        start_time = time.perf_counter()
        inference_function()
        elapsed_time = time.perf_counter() - start_time
        latencies.append(elapsed_time * 1000)

    mean_latency = float(np.mean(latencies))

    return {
        "mean_latency_ms": mean_latency,
        "median_latency_ms": float(np.median(latencies)),
        "p95_latency_ms": float(np.percentile(latencies, 95)),
        "throughput_samples_per_second": float(batch_size / (mean_latency / 1000)),
    }


def benchmark() -> None:
    project_root = Path(__file__).resolve().parents[2]

    model_dir = project_root / "models" / "trained"
    report_dir = project_root / "reports" / "benchmarks"
    report_dir.mkdir(parents=True, exist_ok=True)

    checkpoint = torch.load(
        model_dir / "nn_model.pt",
        map_location="cpu",
        weights_only=True,
    )

    model = CreditScoringNN(input_dim=checkpoint["input_dim"])
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    scaler = joblib.load(model_dir / "nn_preprocessor.joblib")

    test_df = pd.read_csv(project_root / "data" / "processed" / "test_data.csv")

    features = feature_engineering(test_df.drop(columns=["ID", TARGET]))
    features = features[checkpoint["feature_names"]]

    transformed_features = scaler.transform(features).astype(np.float32)

    results = []

    print("CPU:", platform.processor() or "Unknown CPU")
    print("PyTorch version:", torch.__version__)
    print("ONNX Runtime version:", ort.__version__)
    print()

    for thread_count in THREAD_CONFIGURATIONS:
        torch.set_num_threads(thread_count)

        session_options = ort.SessionOptions()
        session_options.intra_op_num_threads = thread_count
        session_options.inter_op_num_threads = 1
        session_options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL

        session = ort.InferenceSession(
            str(model_dir / "credit_scoring_nn.onnx"),
            sess_options=session_options,
            providers=["CPUExecutionProvider"],
        )

        for batch_size in BATCH_SIZES:
            batch = transformed_features[:batch_size]
            tensor_batch = torch.from_numpy(batch)

            iterations = 300 if batch_size <= 32 else 100

            def run_pytorch() -> None:
                with torch.inference_mode():
                    model(tensor_batch)

            def run_onnx() -> None:
                session.run(
                    ["logits"],
                    {"features": batch},
                )

            pytorch_metrics = measure_latency(
                run_pytorch,
                batch_size,
                iterations,
            )
            onnx_metrics = measure_latency(
                run_onnx,
                batch_size,
                iterations,
            )

            results.append(
                {
                    "runtime": "PyTorch",
                    "cpu_threads": thread_count,
                    "batch_size": batch_size,
                    **pytorch_metrics,
                }
            )
            results.append(
                {
                    "runtime": "ONNX Runtime",
                    "cpu_threads": thread_count,
                    "batch_size": batch_size,
                    **onnx_metrics,
                }
            )

    results_df = pd.DataFrame(results)

    output_path = report_dir / "cpu_benchmark.csv"
    results_df.to_csv(output_path, index=False)

    display_columns = [
        "runtime",
        "cpu_threads",
        "batch_size",
        "mean_latency_ms",
        "p95_latency_ms",
        "throughput_samples_per_second",
    ]

    print(results_df[display_columns].to_string(index=False))
    print("\nBenchmark saved to:", output_path)


if __name__ == "__main__":
    benchmark()
