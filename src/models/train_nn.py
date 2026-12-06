import copy
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import torch
from sklearn.metrics import (
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from src.features.build_features import feature_engineering
from src.models.neural_network import CreditScoringNN

RANDOM_STATE = 42
BATCH_SIZE = 256
MAX_EPOCHS = 50
PATIENCE = 7
LEARNING_RATE = 0.001
TARGET = "default.payment.next.month"


def set_random_seed() -> None:
    np.random.seed(RANDOM_STATE)
    torch.manual_seed(RANDOM_STATE)

    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(RANDOM_STATE)


def create_loader(
    features: np.ndarray,
    target: np.ndarray,
    shuffle: bool,
) -> DataLoader:
    dataset = TensorDataset(
        torch.from_numpy(features),
        torch.from_numpy(target),
    )

    return DataLoader(
        dataset,
        batch_size=BATCH_SIZE,
        shuffle=shuffle,
        num_workers=0,
    )


def predict_probabilities(
    model: nn.Module,
    loader: DataLoader,
    device: torch.device,
) -> tuple[np.ndarray, np.ndarray]:
    model.eval()

    probabilities = []
    targets = []

    with torch.inference_mode():
        for features, target in loader:
            features = features.to(device)

            logits = model(features)
            batch_probabilities = torch.sigmoid(logits)

            probabilities.append(batch_probabilities.cpu().numpy())
            targets.append(target.numpy())

    return np.concatenate(probabilities), np.concatenate(targets)


def train() -> None:
    set_random_seed()

    project_root = Path(__file__).resolve().parents[2]
    train_path = project_root / "data" / "processed" / "train_data.csv"
    test_path = project_root / "data" / "processed" / "test_data.csv"

    train_df = pd.read_csv(train_path)
    test_df = pd.read_csv(test_path)

    X = feature_engineering(train_df.drop(columns=["ID", TARGET]))
    y = train_df[TARGET].astype(np.float32)

    X_test_df = feature_engineering(test_df.drop(columns=["ID", TARGET]))
    y_test = test_df[TARGET].to_numpy(dtype=np.float32)

    X_fit_df, X_val_df, y_fit, y_val = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=RANDOM_STATE,
        stratify=y,
    )

    feature_names = X.columns.tolist()

    scaler = StandardScaler()
    X_fit = scaler.fit_transform(X_fit_df).astype(np.float32)
    X_val = scaler.transform(X_val_df).astype(np.float32)
    X_test = scaler.transform(X_test_df).astype(np.float32)

    y_fit_array = y_fit.to_numpy(dtype=np.float32)
    y_val_array = y_val.to_numpy(dtype=np.float32)

    train_loader = create_loader(
        X_fit,
        y_fit_array,
        shuffle=True,
    )
    validation_loader = create_loader(
        X_val,
        y_val_array,
        shuffle=False,
    )
    test_loader = create_loader(
        X_test,
        y_test,
        shuffle=False,
    )

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    model = CreditScoringNN(input_dim=X_fit.shape[1]).to(device)

    negative_count = float((y_fit_array == 0).sum())
    positive_count = float((y_fit_array == 1).sum())
    positive_weight = torch.tensor(
        negative_count / positive_count,
        dtype=torch.float32,
        device=device,
    )

    loss_function = nn.BCEWithLogitsLoss(pos_weight=positive_weight)
    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=LEARNING_RATE,
        weight_decay=0.0001,
    )

    best_validation_auc = -np.inf
    best_state = None
    best_epoch = 0
    epochs_without_improvement = 0
    history = []

    print("Device:", device)
    print("Number of input features:", X_fit.shape[1])
    print("Positive class weight:", positive_weight.item())

    for epoch in range(1, MAX_EPOCHS + 1):
        model.train()
        total_loss = 0.0

        for features, target in train_loader:
            features = features.to(device)
            target = target.to(device)

            optimizer.zero_grad()

            logits = model(features)
            loss = loss_function(logits, target)

            loss.backward()
            optimizer.step()

            total_loss += loss.item() * features.size(0)

        train_loss = total_loss / len(train_loader.dataset)

        validation_probabilities, validation_targets = predict_probabilities(
            model,
            validation_loader,
            device,
        )

        validation_auc = roc_auc_score(
            validation_targets,
            validation_probabilities,
        )

        history.append(
            {
                "epoch": epoch,
                "train_loss": train_loss,
                "validation_roc_auc": validation_auc,
            }
        )

        print(
            f"Epoch {epoch:02d}: "
            f"loss={train_loss:.4f}, "
            f"val_roc_auc={validation_auc:.4f}"
        )

        if validation_auc > best_validation_auc + 0.0001:
            best_validation_auc = validation_auc
            best_epoch = epoch
            best_state = copy.deepcopy(model.state_dict())
            epochs_without_improvement = 0
        else:
            epochs_without_improvement += 1

        if epochs_without_improvement >= PATIENCE:
            print("Early stopping.")
            break

    model.load_state_dict(best_state)

    test_probabilities, test_targets = predict_probabilities(
        model,
        test_loader,
        device,
    )
    test_predictions = (test_probabilities >= 0.5).astype(int)

    metrics = {
        "roc_auc": float(roc_auc_score(test_targets, test_probabilities)),
        "precision": float(
            precision_score(
                test_targets,
                test_predictions,
                zero_division=0,
            )
        ),
        "recall": float(
            recall_score(
                test_targets,
                test_predictions,
                zero_division=0,
            )
        ),
        "f1": float(
            f1_score(
                test_targets,
                test_predictions,
                zero_division=0,
            )
        ),
        "best_validation_roc_auc": float(best_validation_auc),
        "best_epoch": best_epoch,
    }

    model_dir = project_root / "models" / "trained"
    report_dir = project_root / "reports" / "figures"

    model_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)

    checkpoint = {
        "input_dim": X_fit.shape[1],
        "model_state_dict": model.state_dict(),
        "feature_names": feature_names,
        "decision_threshold": 0.5,
    }

    torch.save(checkpoint, model_dir / "nn_model.pt")
    joblib.dump(
        scaler,
        model_dir / "nn_preprocessor.joblib",
    )

    with open(
        report_dir / "nn_metrics.json",
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(metrics, file, indent=4)

    pd.DataFrame(history).to_csv(
        report_dir / "nn_training_history.csv",
        index=False,
    )

    print("\nTest metrics:")

    for metric_name, metric_value in metrics.items():
        if metric_name == "best_epoch":
            print(f"{metric_name}: {metric_value}")
        else:
            print(f"{metric_name}: {metric_value:.4f}")

    print("\nModel saved to:", model_dir / "nn_model.pt")
    print(
        "Preprocessor saved to:",
        model_dir / "nn_preprocessor.joblib",
    )


if __name__ == "__main__":
    train()
