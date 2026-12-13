import argparse
from pathlib import Path

import pandas as pd
from evidently import Report
from evidently.presets import DataDriftPreset

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_REFERENCE_PATH = PROJECT_ROOT / "data" / "processed" / "train_data.csv"
DEFAULT_CURRENT_PATH = PROJECT_ROOT / "data" / "processed" / "test_data.csv"
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "reports" / "monitoring"

EXCLUDED_COLUMNS = {
    "ID",
    "default.payment.next.month",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate an Evidently data drift report."
    )
    parser.add_argument(
        "--reference",
        type=Path,
        default=DEFAULT_REFERENCE_PATH,
        help="Path to the reference CSV dataset.",
    )
    parser.add_argument(
        "--current",
        type=Path,
        default=DEFAULT_CURRENT_PATH,
        help="Path to the current CSV dataset.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directory for HTML and JSON reports.",
    )
    parser.add_argument(
        "--simulate-drift",
        action="store_true",
        help="Artificially shift selected features for a demo.",
    )
    return parser.parse_args()


def load_features(path: Path) -> pd.DataFrame:
    data = pd.read_csv(path)

    feature_columns = [
        column for column in data.columns if column not in EXCLUDED_COLUMNS
    ]

    if not feature_columns:
        raise ValueError(f"No feature columns found in {path}")

    return data[feature_columns].copy()


def simulate_drift(current: pd.DataFrame) -> pd.DataFrame:
    shifted = current.copy()

    shifted["LIMIT_BAL"] = shifted["LIMIT_BAL"] * 2
    shifted["AGE"] = shifted["AGE"] + 15

    amount_columns = [
        "BILL_AMT1",
        "BILL_AMT2",
        "BILL_AMT3",
        "BILL_AMT4",
        "BILL_AMT5",
        "BILL_AMT6",
        "PAY_AMT1",
        "PAY_AMT2",
        "PAY_AMT3",
        "PAY_AMT4",
        "PAY_AMT5",
        "PAY_AMT6",
    ]

    for column in amount_columns:
        shifted[column] = shifted[column] * 2 + 10_000

    return shifted


def validate_columns(
    reference: pd.DataFrame,
    current: pd.DataFrame,
) -> None:
    if list(reference.columns) != list(current.columns):
        raise ValueError("Reference and current datasets have different columns.")


def generate_report(
    reference: pd.DataFrame,
    current: pd.DataFrame,
    output_dir: Path,
) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)

    report = Report(
        metrics=[
            DataDriftPreset(
                method="psi",
                drift_share=0.3,
            )
        ],
        include_tests=True,
    )

    snapshot = report.run(
        current,
        reference,
    )

    html_path = output_dir / "data_drift_report.html"
    json_path = output_dir / "data_drift_report.json"

    snapshot.save_html(str(html_path))
    json_path.write_text(
        snapshot.json(),
        encoding="utf-8",
    )

    return html_path, json_path


def main() -> None:
    args = parse_args()

    reference = load_features(args.reference)
    current = load_features(args.current)

    validate_columns(reference, current)

    if args.simulate_drift:
        current = simulate_drift(current)

    html_path, json_path = generate_report(
        reference=reference,
        current=current,
        output_dir=args.output_dir,
    )

    print("Evidently drift report generated successfully.")
    print(f"Reference rows: {len(reference)}")
    print(f"Current rows: {len(current)}")
    print(f"Features checked: {len(reference.columns)}")
    print(f"Simulated drift: {args.simulate_drift}")
    print(f"HTML report: {html_path}")
    print(f"JSON report: {json_path}")


if __name__ == "__main__":
    main()
