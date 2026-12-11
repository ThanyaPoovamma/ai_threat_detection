"""Automated API integration tests using FastAPI TestClient and isolated SQLite."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.main import create_app
from models.train import train_and_save_models


@pytest.fixture(scope="module")
def trained_model_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    base_dir = tmp_path_factory.mktemp("nids_models")
    data_file = base_dir / "test_flows.csv"
    model_dir = base_dir / "models"
    train_and_save_models(
        data_path=data_file,
        model_dir=model_dir,
        regenerate_data=True,
        random_state=42,
    )
    return model_dir


@pytest.fixture()
def api_client(tmp_path: Path, trained_model_dir: Path) -> TestClient:
    db_file = tmp_path / "test_nids.db"
    app = create_app(
        db_path=db_file,
        model_dir=trained_model_dir,
        seed_sample_data=False,
    )
    with TestClient(app) as client:
        yield client


def test_health_endpoint(api_client: TestClient) -> None:
    response = api_client.get("/api/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "healthy"
    assert payload["models_loaded"] is True
    assert payload["database_connected"] is True


def test_detect_normal_and_suspicious_and_alerts(api_client: TestClient) -> None:
    normal_payload = {
        "duration_seconds": 3.0,
        "bytes_sent": 2500,
        "bytes_received": 24000,
        "packets": 30,
        "destination_port": 443,
        "failed_connections": 0,
        "unique_destinations": 2,
        "syn_packet_ratio": 0.12,
    }
    res_normal = api_client.post("/api/detect", json=normal_payload)
    assert res_normal.status_code == 200
    assert res_normal.json()["prediction"] == "normal"

    suspicious_payload = {
        "duration_seconds": 0.35,
        "bytes_sent": 900,
        "bytes_received": 80,
        "packets": 22,
        "destination_port": 22,
        "failed_connections": 16,
        "unique_destinations": 35,
        "syn_packet_ratio": 0.89,
    }
    res_sus = api_client.post("/api/detect", json=suspicious_payload)
    assert res_sus.status_code == 200
    body = res_sus.json()
    assert body["prediction"] == "suspicious"
    assert body["alert_created"] is True
    assert body["severity"] in {"Low", "Medium", "High"}
    assert "human analyst review" in body["disclaimer"].lower()

    alerts_res = api_client.get("/api/alerts")
    assert alerts_res.status_code == 200
    alerts_data = alerts_res.json()
    assert alerts_data["total_alerts"] >= 1
    alert_id = alerts_data["alerts"][0]["id"]

    patch_res = api_client.patch(
        f"/api/alerts/{alert_id}", json={"status": "Under Review"}
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "Under Review"


def test_detect_invalid_input_returns_422(api_client: TestClient) -> None:
    invalid_payload = {
        "duration_seconds": -5.0,
        "bytes_sent": 100,
        "bytes_received": 100,
        "packets": 5,
        "destination_port": 70000,
        "failed_connections": 0,
        "unique_destinations": 1,
        "syn_packet_ratio": 1.5,
    }
    response = api_client.post("/api/detect", json=invalid_payload)
    assert response.status_code == 422


def test_csv_upload_valid_and_invalid(api_client: TestClient) -> None:
    valid_csv = (
        "duration_seconds,bytes_sent,bytes_received,packets,destination_port,"
        "failed_connections,unique_destinations,syn_packet_ratio\n"
        "2.1,1800,15000,24,443,0,2,0.10\n"
        "0.25,700,100,20,22,14,28,0.88\n"
    )
    upload_res = api_client.post(
        "/api/upload",
        files={"file": ("batch.csv", valid_csv.encode("utf-8"), "text/csv")},
    )
    assert upload_res.status_code == 200
    up_body = upload_res.json()
    assert up_body["records_processed"] == 2
    assert up_body["suspicious_count"] >= 1

    metrics_res = api_client.get("/api/metrics")
    assert metrics_res.status_code == 200
    assert metrics_res.json()["total_records"] == 2

    traffic_res = api_client.get("/api/traffic")
    assert traffic_res.status_code == 200
    assert traffic_res.json()["total_matching"] == 2

    # Invalid CSV missing required columns
    bad_csv = "duration_seconds,bytes_sent\n1.0,500\n"
    bad_res = api_client.post(
        "/api/upload",
        files={"file": ("bad.csv", bad_csv.encode("utf-8"), "text/csv")},
    )
    assert bad_res.status_code == 422

    # Non-CSV extension
    txt_res = api_client.post(
        "/api/upload",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert txt_res.status_code == 400


def test_model_performance_endpoint(api_client: TestClient) -> None:
    response = api_client.get("/api/model/performance")
    assert response.status_code == 200
    data = response.json()
    assert data["available"] is True
    assert data["dataset_type"] == "synthetic"
    assert "random_forest" in data
    assert "isolation_forest" in data
