"""Prediction service combining Random Forest, Isolation Forest, and risk scoring."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from backend.database import db_session
from backend.services.alert_service import AlertService
from backend.services.model_service import ModelService, model_service
from backend.services.preprocessing import (
    FEATURE_COLUMNS,
    extract_feature_indicators,
    validate_and_prepare_dataframe,
)

ANALYST_DISCLAIMER = (
    "Academic prototype output: flagged records are statistical indicators requiring "
    "human analyst review, not confirmed security attacks."
)


def normalize_isolation_score(decision_score: float) -> float:
    """Convert Isolation Forest decision_function into a [0, 1] anomaly score."""
    return float(1.0 / (1.0 + np.exp(4.0 * decision_score)))


def compute_risk_and_severity(
    rf_probability: float, if_normalized_score: float, if_is_anomaly: bool
) -> tuple[float, str]:
    """Compute weighted 0-100 risk score and categorize into Low/Medium/High."""
    risk_score = round((0.70 * rf_probability + 0.30 * if_normalized_score) * 100.0, 2)
    if risk_score >= 75.0 or (rf_probability >= 0.80 and if_is_anomaly):
        severity = "High"
    elif risk_score >= 45.0:
        severity = "Medium"
    else:
        severity = "Low"
    return risk_score, severity


def describe_model_agreement(prediction: str, if_is_anomaly: bool) -> str:
    """Explain agreement between supervised Random Forest and unsupervised Isolation Forest."""
    if prediction == "suspicious" and if_is_anomaly:
        return "Both Random Forest and Isolation Forest flagged this flow"
    if prediction == "suspicious" and not if_is_anomaly:
        return "Random Forest flagged suspicious; Isolation Forest scored within normal bounds"
    if prediction == "normal" and if_is_anomaly:
        return "Random Forest classified normal; Isolation Forest flagged an unsupervised anomaly"
    return "Both models assessed this flow within normal baseline"


class PredictionService:
    """Runs batch/single inference and persists flows and alerts to SQLite."""

    def __init__(
        self,
        ml_service: ModelService | None = None,
        db_path: Path | None = None,
    ) -> None:
        self.ml_service = ml_service or model_service
        self.db_path = db_path
        self.alert_service = AlertService(db_path=db_path)

    def analyze_dataframe(
        self,
        df: pd.DataFrame,
        source: str = "upload",
        persist: bool = True,
    ) -> list[dict[str, Any]]:
        """Validate, predict, score, and optionally persist a DataFrame of flows."""
        X, _, metadata = validate_and_prepare_dataframe(
            df, require_label=False, allow_missing_imputation=True
        )
        rf_pipeline, if_pipeline = self.ml_service.get_pipelines()

        rf_probs = rf_pipeline.predict_proba(X)[:, 1]
        if_preds = if_pipeline.predict(X)
        if_decisions = if_pipeline.decision_function(X)

        # Impute missing numeric values for SQLite storage/indicator inspection using RF imputer
        imputer = rf_pipeline.named_steps["imputer"]
        X_imputed = pd.DataFrame(
            imputer.transform(X), columns=FEATURE_COLUMNS, index=X.index
        )

        now_iso = datetime.now(timezone.utc).isoformat()
        results: list[dict[str, Any]] = []

        if persist:
            with db_session(self.db_path) as conn:
                for idx in range(len(X_imputed)):
                    row_features = X_imputed.iloc[idx].to_dict()
                    meta_row = metadata.iloc[idx]
                    rf_prob = float(rf_probs[idx])
                    if_is_anomaly = int(if_preds[idx]) == -1
                    if_norm = normalize_isolation_score(float(if_decisions[idx]))
                    prediction = "suspicious" if rf_prob >= 0.50 else "normal"
                    risk_score, severity = compute_risk_and_severity(
                        rf_prob, if_norm, if_is_anomaly
                    )
                    indicators = extract_feature_indicators(row_features)
                    if (prediction == "suspicious" or if_is_anomaly) and not indicators:
                        indicators = [
                            "No single threshold exceeded; combined ML features deviated from normal baseline"
                        ]
                    agreement = describe_model_agreement(prediction, if_is_anomaly)

                    cursor = conn.execute(
                        """
                        INSERT INTO traffic_flows (
                            flow_id, timestamp, source_ip, destination_ip, protocol,
                            duration_seconds, bytes_sent, bytes_received, packets,
                            destination_port, failed_connections, unique_destinations,
                            syn_packet_ratio, prediction, rf_probability, if_anomaly_score,
                            if_is_anomaly, risk_score, severity, indicators_json,
                            source, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            str(meta_row["flow_id"]),
                            str(meta_row["timestamp"]),
                            str(meta_row["source_ip"]),
                            str(meta_row["destination_ip"]),
                            str(meta_row["protocol"]),
                            float(row_features["duration_seconds"]),
                            float(row_features["bytes_sent"]),
                            float(row_features["bytes_received"]),
                            float(row_features["packets"]),
                            int(round(row_features["destination_port"])),
                            float(row_features["failed_connections"]),
                            float(row_features["unique_destinations"]),
                            float(row_features["syn_packet_ratio"]),
                            prediction,
                            round(rf_prob, 4),
                            round(if_norm, 4),
                            int(if_is_anomaly),
                            risk_score,
                            severity,
                            json.dumps(indicators),
                            source,
                            now_iso,
                        ),
                    )
                    flow_record_id = int(cursor.lastrowid)
                    flow_record = {
                        "id": flow_record_id,
                        "flow_id": str(meta_row["flow_id"]),
                        "timestamp": str(meta_row["timestamp"]),
                        "source_ip": str(meta_row["source_ip"]),
                        "destination_ip": str(meta_row["destination_ip"]),
                        "protocol": str(meta_row["protocol"]),
                        "duration_seconds": float(row_features["duration_seconds"]),
                        "bytes_sent": float(row_features["bytes_sent"]),
                        "bytes_received": float(row_features["bytes_received"]),
                        "packets": float(row_features["packets"]),
                        "destination_port": int(round(row_features["destination_port"])),
                        "failed_connections": float(row_features["failed_connections"]),
                        "unique_destinations": float(row_features["unique_destinations"]),
                        "syn_packet_ratio": float(row_features["syn_packet_ratio"]),
                        "prediction": prediction,
                        "rf_probability": round(rf_prob, 4),
                        "if_anomaly_score": round(if_norm, 4),
                        "if_is_anomaly": if_is_anomaly,
                        "risk_score": risk_score,
                        "severity": severity,
                        "indicators": indicators,
                        "source": source,
                        "created_at": now_iso,
                    }

                    alert_row = None
                    if prediction == "suspicious" or if_is_anomaly:
                        alert_row = self.alert_service.create_alert_in_tx(
                            conn=conn,
                            flow_record=flow_record,
                            model_agreement=agreement,
                        )

                    results.append(
                        {
                            "flow_record": flow_record,
                            "model_agreement": agreement,
                            "alert": alert_row,
                        }
                    )
        return results

    def analyze_single_flow(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Analyze one flow dictionary, persist to SQLite, and return detection details."""
        if not payload.get("flow_id"):
            payload["flow_id"] = f"FLW-{int(datetime.now(timezone.utc).timestamp() * 1000) % 1_000_000:06d}"
        if not payload.get("timestamp"):
            payload["timestamp"] = datetime.now(timezone.utc).isoformat()

        df = pd.DataFrame([payload])
        analyzed = self.analyze_dataframe(df, source="manual_detect", persist=True)[0]
        flow_record = analyzed["flow_record"]
        alert_row = analyzed["alert"]

        return {
            "prediction": flow_record["prediction"],
            "rf_probability": flow_record["rf_probability"],
            "if_anomaly_score": flow_record["if_anomaly_score"],
            "if_is_anomaly": flow_record["if_is_anomaly"],
            "risk_score": flow_record["risk_score"],
            "severity": flow_record["severity"],
            "model_agreement": analyzed["model_agreement"],
            "indicators": flow_record["indicators"],
            "disclaimer": ANALYST_DISCLAIMER,
            "alert_created": alert_row is not None,
            "flow_record": flow_record,
            "alert": alert_row,
        }
