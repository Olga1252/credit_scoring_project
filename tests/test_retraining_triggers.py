import json
from pathlib import Path

from src.retraining.triggers import (
    calculate_sha256,
    contains_retrain_signal,
    evaluate_retraining_trigger,
)


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def create_source_data(root: Path, content: str = "initial data") -> Path:
    data_path = root / "data/raw/UCI_Credit_Card.csv"
    data_path.parent.mkdir(parents=True, exist_ok=True)
    data_path.write_text(content, encoding="utf-8")
    return data_path


def test_contains_nested_retrain_signal() -> None:
    report = {
        "metrics": {
            "quality": {
                "concept_drift_detected": True,
            }
        }
    }

    assert contains_retrain_signal(report) is True


def test_first_pipeline_run_triggers_retraining(tmp_path: Path) -> None:
    create_source_data(tmp_path)

    result = evaluate_retraining_trigger(tmp_path)

    assert result["should_retrain"] is True
    assert "first_pipeline_run" in result["reasons"]


def test_data_drift_triggers_retraining(tmp_path: Path) -> None:
    data_path = create_source_data(tmp_path)
    write_json(
        tmp_path / "reports/retraining/last_successful_run.json",
        {"data_sha256": calculate_sha256(data_path)},
    )
    write_json(
        tmp_path / "reports/monitoring/data_drift_report.json",
        {"summary": {"dataset_drift": True}},
    )

    result = evaluate_retraining_trigger(tmp_path)

    assert result["should_retrain"] is True
    assert "data_drift" in result["reasons"]


def test_changed_source_data_triggers_retraining(tmp_path: Path) -> None:
    create_source_data(tmp_path, content="new data")
    write_json(
        tmp_path / "reports/retraining/last_successful_run.json",
        {"data_sha256": "old-hash"},
    )

    result = evaluate_retraining_trigger(tmp_path)

    assert result["should_retrain"] is True
    assert "source_data_changed" in result["reasons"]
