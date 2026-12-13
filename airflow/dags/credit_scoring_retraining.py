from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.empty import EmptyOperator
from airflow.operators.python import BranchPythonOperator, PythonOperator
from airflow.utils.trigger_rule import TriggerRule

PROJECT_ROOT = Path(
    os.getenv(
        "CREDIT_SCORING_PROJECT_ROOT",
        Path(__file__).resolve().parents[2],
    )
)
sys.path.insert(0, str(PROJECT_ROOT))

from src.retraining.triggers import (  # noqa: E402
    evaluate_retraining_trigger,
    save_successful_run,
)


def choose_retraining_branch(**context: Any) -> str:
    trigger_result = evaluate_retraining_trigger(PROJECT_ROOT)

    dag_run = context.get("dag_run")
    force_retrain = bool(
        dag_run and dag_run.conf and dag_run.conf.get("force_retrain", False)
    )

    if force_retrain:
        trigger_result["should_retrain"] = True
        trigger_result["reasons"].append("manual_force_retrain")

    context["ti"].xcom_push(
        key="trigger_result",
        value=trigger_result,
    )

    if trigger_result["should_retrain"]:
        return "retrain_model"

    return "skip_retraining"


def validate_candidate_model() -> None:
    import onnxruntime as ort

    required_files = [
        PROJECT_ROOT / "models/trained/credit_scoring_nn.onnx",
        PROJECT_ROOT / "models/trained/credit_scoring_nn_int8.onnx",
        PROJECT_ROOT / "models/trained/nn_metadata.json",
        PROJECT_ROOT / "models/trained/nn_preprocessor.joblib",
    ]

    missing_files = [
        str(path)
        for path in required_files
        if not path.exists() or path.stat().st_size == 0
    ]
    if missing_files:
        raise FileNotFoundError(f"Missing retraining artifacts: {missing_files}")

    for model_path in required_files[:2]:
        ort.InferenceSession(
            str(model_path),
            providers=["CPUExecutionProvider"],
        )


def record_successful_run(**context: Any) -> None:
    trigger_result = context["ti"].xcom_pull(
        task_ids="check_retraining_trigger",
        key="trigger_result",
    )
    save_successful_run(PROJECT_ROOT, trigger_result)


default_args = {
    "owner": "mlops",
    "depends_on_past": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
}


with DAG(
    dag_id="credit_scoring_automatic_retraining",
    description="Retrain the credit scoring model on drift or new data",
    default_args=default_args,
    start_date=datetime(2026, 1, 1, tzinfo=timezone.utc),
    schedule="0 3 * * 0",
    catchup=False,
    max_active_runs=1,
    tags=["credit-scoring", "mlops", "retraining"],
) as dag:
    check_trigger = BranchPythonOperator(
        task_id="check_retraining_trigger",
        python_callable=choose_retraining_branch,
    )

    retrain_model = BashOperator(
        task_id="retrain_model",
        bash_command=(
            'cd "$PROJECT_ROOT" && '
            "python -m dvc repro prepare train_nn export_onnx "
            "export_metadata quantize_onnx"
        ),
        env={"PROJECT_ROOT": str(PROJECT_ROOT)},
        append_env=True,
    )

    validate_model = PythonOperator(
        task_id="validate_candidate_model",
        python_callable=validate_candidate_model,
    )

    save_state = PythonOperator(
        task_id="save_successful_run",
        python_callable=record_successful_run,
    )

    skip_retraining = EmptyOperator(
        task_id="skip_retraining",
    )

    pipeline_complete = EmptyOperator(
        task_id="pipeline_complete",
        trigger_rule=TriggerRule.NONE_FAILED_MIN_ONE_SUCCESS,
    )

    check_trigger >> retrain_model
    retrain_model >> validate_model >> save_state >> pipeline_complete

    check_trigger >> skip_retraining >> pipeline_complete
