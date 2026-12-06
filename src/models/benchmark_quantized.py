from pathlib import Path

import joblib
import numpy as np
import onnxruntime as ort
import pandas as pd
import torch

from src.features.build_features import feature_engineering
from src.models.benchmark_cpu import measure_latency

TARGET = "default.payment.next.month"
BATCH_SIZES = [1, 32, 256, 1024]
CPU_THREADS = 2


def create_session(model_path: Path) -> ort.InferenceSession:
    options = ort.SessionOptions()
    options.intra_op_num_threads = CPU_THREADS
    options.inter_op_num_threads = 1
    options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL

    return ort.InferenceSession(
        str(model_path),
        sess_options=options,
        providers=["CPUExecutionProvider"],
    )


def benchmark_quantized_model() -> None:
    project_root = Path(__file__).resolve().parents[2]

    model_dir = project_root / "models" / "trained"
    report_dir = project_root / "reports" / "benchmarks"
    report_dir.mkdir(parents=True, exist_ok=True)

    checkpoint = torch.load(
        model_dir / "nn_model.pt",
        map_location="cpu",
        weights_only=True,
    )

    scaler = joblib.load(model_dir / "nn_preprocessor.joblib")

    test_df = pd.read_csv(project_root / "data" / "processed" / "test_data.csv")

    features = feature_engineering(test_df.drop(columns=["ID", TARGET]))
    features = features[checkpoint["feature_names"]]

    transformed_features = scaler.transform(features).astype(np.float32)

    original_session = create_session(model_dir / "credit_scoring_nn.onnx")
    quantized_session = create_session(model_dir / "credit_scoring_nn_int8.onnx")

    results = []

    for batch_size in BATCH_SIZES:
        batch = transformed_features[:batch_size]
        iterations = 300 if batch_size <= 32 else 100

        def run_original() -> None:
            original_session.run(
                ["logits"],
                {"features": batch},
            )

        def run_quantized() -> None:
            quantized_session.run(
                ["logits"],
                {"features": batch},
            )

        original_metrics = measure_latency(
            run_original,
            batch_size,
            iterations,
        )
        quantized_metrics = measure_latency(
            run_quantized,
            batch_size,
            iterations,
        )

        results.append(
            {
                "model": "ONNX FP32",
                "cpu_threads": CPU_THREADS,
                "batch_size": batch_size,
                **original_metrics,
            }
        )
        results.append(
            {
                "model": "ONNX INT8",
                "cpu_threads": CPU_THREADS,
                "batch_size": batch_size,
                **quantized_metrics,
            }
        )

    results_df = pd.DataFrame(results)

    fp32_latency = results_df[results_df["model"] == "ONNX FP32"].set_index(
        "batch_size"
    )["mean_latency_ms"]
    int8_latency = results_df[results_df["model"] == "ONNX INT8"].set_index(
        "batch_size"
    )["mean_latency_ms"]

    speedup = fp32_latency / int8_latency

    results_df["speedup_vs_fp32"] = results_df.apply(
        lambda row: (
            speedup.loc[row["batch_size"]] if row["model"] == "ONNX INT8" else 1.0
        ),
        axis=1,
    )

    output_path = report_dir / "quantized_cpu_benchmark.csv"
    results_df.to_csv(output_path, index=False)

    display_columns = [
        "model",
        "batch_size",
        "mean_latency_ms",
        "p95_latency_ms",
        "throughput_samples_per_second",
        "speedup_vs_fp32",
    ]

    print("CPU threads:", CPU_THREADS)
    print(results_df[display_columns].to_string(index=False))
    print("\nBenchmark saved to:", output_path)


if __name__ == "__main__":
    benchmark_quantized_model()
