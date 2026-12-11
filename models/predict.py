"""Standalone inference helper using locally trained NIDS pipelines."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import settings
from backend.services.preprocessing import (
    extract_feature_indicators,
    prepare_single_flow,
    validate_and_prepare_dataframe,
)


def normalize_isolation_score(decision_score: float) -> float:
    """Map Isolation Forest decision_function output to [0, 1] anomaly likelihood.

    Negative decision_function values indicate outliers -> values > 0.5.
    """
    return float(1.0 / (1.0 + np.exp(4.0 * decision_score)))


def categorize_risk(
    rf_probability: float, if_normalized_score: float, if_is_anomaly: bool
) -> tuple[float, str]:
    """Combine supervised and unsupervised outputs into transparent risk score and severity."""
    risk_score = round((0.70 * rf_probability + 0.30 * if_normalized_score) * 100.0, 2)
    if risk_score >= 75.0 or (rf_probability >= 0.80 and if_is_anomaly):
        severity = "High"
    elif risk_score >= 45.0:
        severity = "Medium"
    else:
        severity = "Low"
    return risk_score, severity


def predict_single_flow(
    flow: dict[str, Any], model_dir: Path | None = None
) -> dict[str, Any]:
    """Run Random Forest and Isolation Forest inference on a single flow dictionary."""
    resolved_models = model_dir or settings.MODEL_DIR
    rf_pipeline = joblib.load(resolved_models / "rf_pipeline.joblib")
    if_pipeline = joblib.load(resolved_models / "if_pipeline.joblib")

    X = prepare_single_flow(flow)
    rf_prob = float(rf_pipeline.predict_proba(X)[0, 1])
    if_raw_pred = int(if_pipeline.predict(X)[0])
    if_decision = float(if_pipeline.decision_function(X)[0])
    if_is_anomaly = if_raw_pred == -1
    if_norm_score = normalize_isolation_score(if_decision)

    prediction = "suspicious" if rf_prob >= 0.50 else "normal"
    risk_score, severity = categorize_risk(rf_prob, if_norm_score, if_is_anomaly)
    indicators = extract_feature_indicators(flow)

    return {
        "prediction": prediction,
        "rf_probability": round(rf_prob, 4),
        "if_anomaly_score": round(if_norm_score, 4),
        "if_decision_value": round(if_decision, 4),
        "if_is_anomaly": if_is_anomaly,
        "risk_score": risk_score,
        "severity": severity,
        "indicators": indicators,
    }


def predict_csv(csv_path: Path, model_dir: Path | None = None) -> list[dict[str, Any]]:
    """Run batch inference on a CSV file of network-flow records."""
    resolved_models = model_dir or settings.MODEL_DIR
    rf_pipeline = joblib.load(resolved_models / "rf_pipeline.joblib")
    if_pipeline = joblib.load(resolved_models / "if_pipeline.joblib")

    df = pd.read_csv(csv_path)
    X, _, metadata = validate_and_prepare_dataframe(df, require_label=False)

    rf_probs = rf_pipeline.predict_proba(X)[:, 1]
    if_preds = if_pipeline.predict(X)
    if_decisions = if_pipeline.decision_function(X)

    results: list[dict[str, Any]] = []
    for idx in range(len(X)):
        row_dict = X.iloc[idx].to_dict()
        rf_prob = float(rf_probs[idx])
        if_is_anomaly = int(if_preds[idx]) == -1
        if_norm = normalize_isolation_score(float(if_decisions[idx]))
        prediction = "suspicious" if rf_prob >= 0.50 else "normal"
        risk_score, severity = categorize_risk(rf_prob, if_norm, if_is_anomaly)
        results.append(
            {
                "flow_id": str(metadata.iloc[idx]["flow_id"]),
                "prediction": prediction,
                "rf_probability": round(rf_prob, 4),
                "if_anomaly_score": round(if_norm, 4),
                "if_is_anomaly": if_is_anomaly,
                "risk_score": risk_score,
                "severity": severity,
                "indicators": extract_feature_indicators(row_dict),
            }
        )
    return results


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Predict network-flow risk using saved NIDS models."
    )
    parser.add_argument("--csv", type=Path, help="Optional CSV file path for batch prediction.")
    parser.add_argument("--model-dir", type=Path, default=settings.MODEL_DIR)
    args = parser.parse_args()

    if args.csv:
        output = predict_csv(args.csv, model_dir=args.model_dir)
        print(json.dumps(output[:10], indent=2))
    else:
        sample_flow = {
            "duration_seconds": 0.45,
            "bytes_sent": 1200,
            "bytes_received": 180,
            "packets": 24,
            "destination_port": 22,
            "failed_connections": 9,
            "unique_destinations": 18,
            "syn_packet_ratio": 0.85,
        }
        print(json.dumps(predict_single_flow(sample_flow, model_dir=args.model_dir), indent=2))


if __name__ == "__main__":
    main()
