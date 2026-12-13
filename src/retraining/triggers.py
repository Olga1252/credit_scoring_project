from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

RETRAIN_SIGNAL_KEYS = {
    "dataset_drift",
    "drift_detected",
    "concept_drift_detected",
    "should_retrain",
}


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def contains_retrain_signal(value: Any) -> bool:
    if isinstance(value, dict):
        for key, nested_value in value.items():
            if key in RETRAIN_SIGNAL_KEYS and nested_value is True:
                return True
            if contains_retrain_signal(nested_value):
                return True

    if isinstance(value, list):
        return any(contains_retrain_signal(item) for item in value)

    return False


def calculate_sha256(path: Path) -> str | None:
    if not path.exists():
        return None

    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def evaluate_retraining_trigger(project_root: str | Path) -> dict[str, Any]:
    root = Path(project_root)
    reasons: list[str] = []

    reports = {
        "data_drift": root / "reports/monitoring/data_drift_report.json",
        "model_performance": (
            root / "reports/monitoring/model_performance_report.json"
        ),
    }

    for report_name, report_path in reports.items():
        report = load_json(report_path)
        if contains_retrain_signal(report):
            reasons.append(report_name)

    data_path = root / "data/raw/UCI_Credit_Card.csv"
    state_path = root / "reports/retraining/last_successful_run.json"

    current_data_hash = calculate_sha256(data_path)
    previous_state = load_json(state_path)
    previous_data_hash = previous_state.get("data_sha256")

    if not previous_state:
        reasons.append("first_pipeline_run")
    elif current_data_hash != previous_data_hash:
        reasons.append("source_data_changed")

    return {
        "should_retrain": bool(reasons),
        "reasons": reasons,
        "data_sha256": current_data_hash,
    }


def save_successful_run(
    project_root: str | Path,
    trigger_result: dict[str, Any],
) -> Path:
    root = Path(project_root)
    state_path = root / "reports/retraining/last_successful_run.json"
    state_path.parent.mkdir(parents=True, exist_ok=True)

    state = {
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "data_sha256": trigger_result.get("data_sha256"),
        "trigger_reasons": trigger_result.get("reasons", []),
    }

    with state_path.open("w", encoding="utf-8") as file:
        json.dump(state, file, indent=2)

    return state_path
