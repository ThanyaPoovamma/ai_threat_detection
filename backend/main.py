"""FastAPI application entry point for the AI-Powered Network Intrusion Detection System."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

import pandas as pd
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import settings
from backend.database import db_session, init_db
from backend.routes import alerts, detection, metrics, traffic
from backend.services.alert_service import AlertService
from backend.services.model_service import ModelService
from backend.services.prediction import PredictionService


def _seed_initial_records_if_empty(
    prediction_service: PredictionService,
    db_path: Path,
    data_path: Path,
    limit: int,
) -> None:
    """Populate SQLite with initial analyzed sample flows on first run."""
    if not data_path.is_file() or not prediction_service.ml_service.artifacts_exist():
        return

    with db_session(db_path) as conn:
        row = conn.execute("SELECT COUNT(*) AS cnt FROM traffic_flows").fetchone()
        if row and int(row["cnt"]) > 0:
            return

    df = pd.read_csv(data_path).head(limit)
    if not df.empty:
        prediction_service.analyze_dataframe(df, source="sample_seed", persist=True)


def create_app(
    db_path: Path | None = None,
    model_dir: Path | None = None,
    seed_sample_data: bool | None = None,
) -> FastAPI:
    """Application factory supporting both production startup and isolated pytest runs."""
    resolved_db = db_path or settings.SQLITE_DB_PATH
    resolved_models = model_dir or settings.MODEL_DIR
    should_seed = (
        settings.AUTO_SEED_SAMPLE_DATA
        if seed_sample_data is None
        else seed_sample_data
    )

    ml_service = ModelService(model_dir=resolved_models)
    alert_service = AlertService(db_path=resolved_db)
    prediction_service = PredictionService(ml_service=ml_service, db_path=resolved_db)

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        init_db(resolved_db)
        if ml_service.artifacts_exist():
            ml_service.load_models()
        if should_seed:
            _seed_initial_records_if_empty(
                prediction_service=prediction_service,
                db_path=resolved_db,
                data_path=settings.DATA_PATH,
                limit=settings.SEED_RECORD_LIMIT,
            )
        yield

    application = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "Defensive academic research prototype for network-flow anomaly and "
            "suspicious-traffic analytics using Random Forest and Isolation Forest."
        ),
        lifespan=lifespan,
    )

    application.state.db_path = resolved_db
    application.state.model_service = ml_service
    application.state.alert_service = alert_service
    application.state.prediction_service = prediction_service

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(metrics.router)
    application.include_router(traffic.router)
    application.include_router(detection.router)
    application.include_router(alerts.router)

    return application


app = create_app()
