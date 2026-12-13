import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from sklearn.metrics import (
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

from src.api.model_service import ONNXModelService

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "test_data.csv"
DEFAULT_MODEL_DIR = PROJECT_ROOT / "deployment" / "model"
DEFAULT_BASELINE_PATH = (
    PROJECT_ROOT / "config" / "monitoring" / "model_quality_baseline.json"
)
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "reports" / "monitoring"

TARGET_COLUMN = "default.payment.next.month"
EXCLUDED_COLUMNS = {
    "ID",
    TARGET_COLUMN,
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=("Check model performance decay on newly labelled data.")
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=DEFAULT_DATA_PATH,
    )
    parser.add_argument(
        "--model-dir",
        type=Path,
        default=DEFAULT_MODEL_DIR,
    )
    parser.add_argument(
        "--baseline",
        type=Path,
        default=DEFAULT_BASELINE_PATH,
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
    )
    parser.add_argument(
        "--simulate-concept-drift",
        action="store_true",
        help="Shuffle labels to demonstrate performance decay.",
    )
    return parser.parse_args()


def load_model(model_dir: Path) -> ONNXModelService:
    return ONNXModelService(
        model_path=model_dir / "credit_scoring_nn.onnx",
        preprocessor_path=model_dir / "nn_preprocessor.joblib",
        metadata_path=model_dir / "nn_metadata.json",
    )


def load_data(
    path: Path,
) -> tuple[pd.DataFrame, pd.Series]:
    data = pd.read_csv(path)

    if TARGET_COLUMN not in data.columns:
        raise ValueError(f"Target column {TARGET_COLUMN!r} is missing.")

    feature_columns = [
        column for column in data.columns if column not in EXCLUDED_COLUMNS
    ]

    features = data[feature_columns].copy()
    target = data[TARGET_COLUMN].astype(int).copy()

    return features, target


def predict_dataset(
    model: ONNXModelService,
    features: pd.DataFrame,
) -> tuple[list[int], list[float]]:
    predicted_classes: list[int] = []
    probabilities: list[float] = []

    rows = features.to_dict(orient="records")

    for index, row in enumerate(rows, start=1):
        result = model.predict(row)

        predicted_classes.append(int(result["predicted_class"]))
        probabilities.append(float(result["default_probability"]))

        if index % 1000 == 0:
            print(f"Processed {index}/{len(rows)} rows")

    return predicted_classes, probabilities


def calculate_metrics(
    target: pd.Series,
    predicted_classes: list[int],
    probabilities: list[float],
) -> dict[str, float]:
    return {
        "roc_auc": float(roc_auc_score(target, probabilities)),
        "precision": float(
            precision_score(
                target,
                predicted_classes,
                zero_division=0,
            )
        ),
        "recall": float(
            recall_score(
                target,
                predicted_classes,
                zero_division=0,
            )
        ),
        "f1": float(
            f1_score(
                target,
                predicted_classes,
                zero_division=0,
            )
        ),
    }


def evaluate_decay(
    current_metrics: dict[str, float],
    baseline: dict,
) -> tuple[dict[str, float], list[str]]:
    baseline_metrics = baseline["metrics"]
    allowed_drop = baseline["maximum_allowed_drop"]

    metric_drops: dict[str, float] = {}
    violations: list[str] = []

    for metric_name, baseline_value in baseline_metrics.items():
        current_value = current_metrics[metric_name]
        drop = float(baseline_value - current_value)

        metric_drops[metric_name] = drop

        if drop > float(allowed_drop[metric_name]):
            violations.append(metric_name)

    return metric_drops, violations


def save_report(
    report: dict,
    output_dir: Path,
    simulated: bool,
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)

    filename = (
        "model_performance_report_simulated.json"
        if simulated
        else "model_performance_report.json"
    )
    output_path = output_dir / filename

    output_path.write_text(
        json.dumps(
            report,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    return output_path


def main() -> None:
    args = parse_args()

    baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
    features, target = load_data(args.data)

    if args.simulate_concept_drift:
        target = target.sample(
            frac=1,
            random_state=42,
        ).reset_index(drop=True)

    model = load_model(args.model_dir)

    predicted_classes, probabilities = predict_dataset(
        model=model,
        features=features,
    )

    current_metrics = calculate_metrics(
        target=target,
        predicted_classes=predicted_classes,
        probabilities=probabilities,
    )

    metric_drops, violations = evaluate_decay(
        current_metrics=current_metrics,
        baseline=baseline,
    )

    should_retrain = bool(violations)

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "model_name": baseline["model_name"],
        "model_version": baseline["model_version"],
        "data_path": str(args.data),
        "rows_evaluated": len(features),
        "simulated_concept_drift": (args.simulate_concept_drift),
        "baseline_metrics": baseline["metrics"],
        "current_metrics": current_metrics,
        "metric_drops": metric_drops,
        "violations": violations,
        "concept_drift_detected": should_retrain,
        "performance_decay_detected": should_retrain,
        "should_retrain": should_retrain,
    }

    output_path = save_report(
        report=report,
        output_dir=args.output_dir,
        simulated=args.simulate_concept_drift,
    )

    print("Model performance check completed.")
    print(f"Rows evaluated: {len(features)}")

    for name, value in current_metrics.items():
        print(f"{name}: {value:.4f}")

    print(f"Violations: {violations}")
    print(f"Concept drift detected: {should_retrain}")
    print(f"Should retrain: {should_retrain}")
    print(f"Report: {output_path}")


if __name__ == "__main__":
    main()
