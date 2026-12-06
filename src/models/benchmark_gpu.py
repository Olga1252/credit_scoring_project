import platform
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from src.models.neural_network import CreditScoringNN

BATCH_SIZES = [1, 32, 256, 1024, 4096]
WARMUP_RUNS = 30


def synchronize(device: torch.device) -> None:
    if device.type == "cuda":
        torch.cuda.synchronize()


def measure_latency(
    model: CreditScoringNN,
    features: torch.Tensor,
    device: torch.device,
    iterations: int,
) -> dict:
    model.eval()

    with torch.inference_mode():
        for _ in range(WARMUP_RUNS):
            model(features)

        synchronize(device)
        latencies = []

        for _ in range(iterations):
            synchronize(device)
            start_time = time.perf_counter()

            model(features)

            synchronize(device)
            elapsed_time = time.perf_counter() - start_time
            latencies.append(elapsed_time * 1000)

    mean_latency = float(np.mean(latencies))
    batch_size = features.shape[0]

    return {
        "mean_latency_ms": mean_latency,
        "median_latency_ms": float(np.median(latencies)),
        "p95_latency_ms": float(np.percentile(latencies, 95)),
        "throughput_samples_per_second": float(batch_size / (mean_latency / 1000)),
    }


def benchmark() -> None:
    project_root = Path(__file__).resolve().parents[2]
    checkpoint_path = project_root / "models" / "trained" / "nn_model.pt"
    report_dir = project_root / "reports" / "benchmarks"
    report_dir.mkdir(parents=True, exist_ok=True)

    checkpoint = torch.load(
        checkpoint_path,
        map_location="cpu",
        weights_only=True,
    )

    input_dim = checkpoint["input_dim"]

    devices = [
        (
            "CPU",
            torch.device("cpu"),
            platform.processor() or "CPU",
        )
    ]

    torch.set_num_threads(2)

    if torch.cuda.is_available():
        devices.append(
            (
                "GPU",
                torch.device("cuda"),
                torch.cuda.get_device_name(0),
            )
        )
    else:
        print("CUDA GPU is not available. " "Only CPU benchmark will run.")

    results = []

    for device_type, device, device_name in devices:
        model = CreditScoringNN(input_dim=input_dim)
        model.load_state_dict(checkpoint["model_state_dict"])
        model = model.to(device)
        model.eval()

        for batch_size in BATCH_SIZES:
            torch.manual_seed(42)

            features = torch.randn(
                batch_size,
                input_dim,
                dtype=torch.float32,
                device=device,
            )

            iterations = 300 if batch_size <= 32 else 100

            metrics = measure_latency(
                model,
                features,
                device,
                iterations,
            )

            results.append(
                {
                    "device_type": device_type,
                    "device_name": device_name,
                    "batch_size": batch_size,
                    **metrics,
                }
            )

    results_df = pd.DataFrame(results)
    output_path = report_dir / "gpu_benchmark.csv"
    results_df.to_csv(output_path, index=False)

    display_columns = [
        "device_type",
        "device_name",
        "batch_size",
        "mean_latency_ms",
        "p95_latency_ms",
        "throughput_samples_per_second",
    ]

    print(results_df[display_columns].to_string(index=False))
    print("\nBenchmark saved to:", output_path)


if __name__ == "__main__":
    benchmark()
