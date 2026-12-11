"""Model evaluation helpers for Random Forest and Isolation Forest."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import settings
from backend.services.preprocessing import FEATURE_COLUMNS, validate_and_prepare_dataframe


def compute_classification_metrics(
    y_true: np.ndarray | pd.Series,
    y_pred: np.ndarray,
    y_scores: np.ndarray | None = None,
) -> dict[str, Any]:
    """Compute standard binary classification metrics without fabrication."""
    y_true_arr = np.asarray(y_true, dtype=int)
    y_pred_arr = np.asarray(y_pred, dtype=int)

    cm = confusion_matrix(y_true_arr, y_pred_arr, labels=[0, 1])
    tn, fp, fn, tp = [int(x) for x in cm.ravel()]

    roc_auc: float | None = None
    if y_scores is not None and len(np.unique(y_true_arr)) == 2:
        roc_auc = round(float(roc_auc_score(y_true_arr, y_scores)), 4)

    return {
        "accuracy": round(float(accuracy_score(y_true_arr, y_pred_arr)), 4),
        "precision": round(
            float(precision_score(y_true_arr, y_pred_arr, zero_division=0)), 4
        ),
        "recall": round(
            float(recall_score(y_true_arr, y_pred_arr, zero_division=0)), 4
        ),
        "f1_score": round(
            float(f1_score(y_true_arr, y_pred_arr, zero_division=0)), 4
        ),
        "roc_auc": roc_auc,
        "confusion_matrix": {
            "labels": ["normal", "suspicious"],
            "matrix": [[tn, fp], [fn, tp]],
            "tn": tn,
            "fp": fp,
            "fn": fn,
            "tp": tp,
        },
    }


def evaluate_random_forest(
    rf_pipeline: Any, X_test: pd.DataFrame, y_test: pd.Series
) -> dict[str, Any]:
    """Evaluate a trained Random Forest pipeline on a held-out test split."""
    y_pred = rf_pipeline.predict(X_test)
    y_prob = rf_pipeline.predict_proba(X_test)[:, 1]
    metrics = compute_classification_metrics(y_test, y_pred, y_scores=y_prob)

    classifier = rf_pipeline.named_steps["classifier"]
    importances = classifier.feature_importances_
    feature_importance = sorted(
        [
            {"feature": name, "importance": round(float(score), 4)}
            for name, score in zip(FEATURE_COLUMNS, importances)
        ],
        key=lambda item: item["importance"],
        reverse=True,
    )
    metrics["feature_importance"] = feature_importance
    return metrics


def evaluate_isolation_forest(
    if_pipeline: Any, X_test: pd.DataFrame, y_test: pd.Series
) -> dict[str, Any]:
    """Evaluate an unsupervised Isolation Forest pipeline against held-out labels."""
    raw_pred = if_pipeline.predict(X_test)
    # IsolationForest outputs -1 for anomalies (suspicious=1) and 1 for inliers (normal=0)
    y_pred = (raw_pred == -1).astype(int)
    decision_scores = if_pipeline.decision_function(X_test)
    # Negate decision_function so larger values indicate higher anomaly likelihood
    anomaly_scores = -decision_scores
    return compute_classification_metrics(y_test, y_pred, y_scores=anomaly_scores)


def evaluate_saved_models(
    data_path: Path | None = None, model_dir: Path | None = None
) -> dict[str, Any]:
    """Load saved pipelines and evaluate them on a labeled CSV dataset."""
    resolved_data = data_path or settings.DATA_PATH
    resolved_models = model_dir or settings.MODEL_DIR

    rf_pipeline = joblib.load(resolved_models / "rf_pipeline.joblib")
    if_pipeline = joblib.load(resolved_models / "if_pipeline.joblib")

    df = pd.read_csv(resolved_data)
    X, y, _ = validate_and_prepare_dataframe(df, require_label=True)
    assert y is not None

    return {
        "dataset_path": str(resolved_data),
        "samples_evaluated": int(len(X)),
        "random_forest": evaluate_random_forest(rf_pipeline, X, y),
        "isolation_forest": evaluate_isolation_forest(if_pipeline, X, y),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate saved NIDS models against a labeled CSV dataset."
    )
    parser.add_argument("--data", type=Path, default=settings.DATA_PATH)
    parser.add_argument("--model-dir", type=Path, default=settings.MODEL_DIR)
    args = parser.parse_args()

    results = evaluate_saved_models(data_path=args.data, model_dir=args.model_dir)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
