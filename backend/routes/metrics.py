"""Routes for health check, overview dashboard metrics, and model performance."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from backend.config import settings
from backend.database import db_session
from backend.schemas import (
    AlertOut,
    HealthResponse,
    MetricsResponse,
    ModelPerformanceResponse,
)
from backend.services.prediction import ANALYST_DISCLAIMER

router = APIRouter(prefix="/api", tags=["Metrics"])


@router.get("/health", response_model=HealthResponse)
def health_check(request: Request) -> HealthResponse:
    """Verify backend availability, SQLite connectivity, and ML model readiness."""
    db_path = getattr(request.app.state, "db_path", None)
    model_service = request.app.state.model_service

    db_ok = False
    total_records = 0
    try:
        with db_session(db_path) as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM traffic_flows").fetchone()
            total_records = int(row["cnt"]) if row else 0
            db_ok = True
    except Exception:
        db_ok = False

    models_loaded = model_service.is_loaded() or model_service.artifacts_exist()
    overall = "healthy" if (db_ok and models_loaded) else "degraded"

    return HealthResponse(
        status=overall,
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        models_loaded=models_loaded,
        database_connected=db_ok,
        total_records_in_db=total_records,
    )


@router.get("/metrics", response_model=MetricsResponse)
def get_metrics(request: Request) -> MetricsResponse:
    """Compute real-time dashboard KPIs and recent alerts from SQLite."""
    db_path = getattr(request.app.state, "db_path", None)
    alert_service = request.app.state.alert_service

    with db_session(db_path) as conn:
        flow_row = conn.execute(
            """
            SELECT COUNT(*) AS total,
                   COALESCE(SUM(CASE WHEN prediction = 'normal' THEN 1 ELSE 0 END), 0) AS normal_cnt,
                   COALESCE(SUM(CASE WHEN prediction = 'suspicious' THEN 1 ELSE 0 END), 0) AS suspicious_cnt
            FROM traffic_flows
            """
        ).fetchone()

    total_records = int(flow_row["total"]) if flow_row else 0
    normal_count = int(flow_row["normal_cnt"]) if flow_row else 0
    suspicious_count = int(flow_row["suspicious_cnt"]) if flow_row else 0
    suspicious_pct = (
        round((suspicious_count / total_records) * 100.0, 2)
        if total_records > 0
        else 0.0
    )

    alert_summary = alert_service.list_alerts(limit=6)
    open_alerts = alert_summary["status_counts"].get("Open", 0)

    traffic_distribution = [
        {"name": "Normal Traffic", "count": normal_count, "fill": "#06b6d4"},
        {"name": "Suspicious Indicators", "count": suspicious_count, "fill": "#f59e0b"},
    ]

    return MetricsResponse(
        total_records=total_records,
        normal_count=normal_count,
        suspicious_count=suspicious_count,
        suspicious_percentage=suspicious_pct,
        total_alerts=alert_summary["total_alerts"],
        open_alerts=open_alerts,
        severity_breakdown=alert_summary["severity_counts"],
        traffic_distribution=traffic_distribution,
        recent_alerts=[AlertOut(**a) for a in alert_summary["alerts"]],
        disclaimer=ANALYST_DISCLAIMER,
    )


@router.get("/model/performance", response_model=ModelPerformanceResponse)
def get_model_performance(request: Request) -> ModelPerformanceResponse:
    """Return saved test-split evaluation metrics for Random Forest and Isolation Forest."""
    model_service = request.app.state.model_service
    try:
        metrics = model_service.get_performance_metrics()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return ModelPerformanceResponse(
        available=True,
        dataset_type=metrics.get("dataset_type", "synthetic"),
        evaluation_disclaimer=metrics.get(
            "evaluation_disclaimer",
            "Evaluated on synthetic held-out split; not validated on real network traffic.",
        ),
        trained_at=metrics.get("trained_at", ""),
        total_samples=int(metrics.get("total_samples", 0)),
        train_samples=int(metrics.get("train_samples", 0)),
        test_samples=int(metrics.get("test_samples", 0)),
        class_distribution=metrics.get("class_distribution", {}),
        random_forest=metrics.get("random_forest", {}),
        isolation_forest=metrics.get("isolation_forest", {}),
    )
