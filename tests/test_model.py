"""Automated tests for ML training, evaluation, and prediction."""

from __future__ import annotations

from pathlib import Path

from models.predict import predict_single_flow
from models.train import train_and_save_models


def test_training_and_prediction_pipeline(tmp_path: Path) -> None:
    data_file = tmp_path / "synthetic_flows.csv"
    model_dir = tmp_path / "artifacts"

    metrics = train_and_save_models(
        data_path=data_file,
        model_dir=model_dir,
        regenerate_data=True,
        random_state=42,
    )

    assert data_file.is_file()
    assert (model_dir / "rf_pipeline.joblib").is_file()
    assert (model_dir / "if_pipeline.joblib").is_file()
    assert (model_dir / "model_metrics.json").is_file()

    assert metrics["dataset_type"] == "synthetic"
    rf = metrics["random_forest"]
    iso = metrics["isolation_forest"]
    assert 0.80 <= rf["accuracy"] <= 1.0
    assert 0.0 <= iso["accuracy"] <= 1.0
    cm = rf["confusion_matrix"]
    assert cm["tn"] + cm["fp"] + cm["fn"] + cm["tp"] == metrics["test_samples"]

    normal_flow = {
        "duration_seconds": 2.2,
        "bytes_sent": 2100,
        "bytes_received": 19500,
        "packets": 26,
        "destination_port": 443,
        "failed_connections": 0,
        "unique_destinations": 2,
        "syn_packet_ratio": 0.11,
    }
    normal_res = predict_single_flow(normal_flow, model_dir=model_dir)
    assert normal_res["prediction"] == "normal"
    assert normal_res["rf_probability"] < 0.5

    suspicious_flow = {
        "duration_seconds": 0.3,
        "bytes_sent": 850,
        "bytes_received": 100,
        "packets": 20,
        "destination_port": 22,
        "failed_connections": 15,
        "unique_destinations": 32,
        "syn_packet_ratio": 0.90,
    }
    sus_res = predict_single_flow(suspicious_flow, model_dir=model_dir)
    assert sus_res["prediction"] == "suspicious"
    assert sus_res["rf_probability"] >= 0.5
    assert sus_res["severity"] in {"Medium", "High"}
    assert len(sus_res["indicators"]) > 0
