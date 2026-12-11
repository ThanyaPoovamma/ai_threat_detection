"""Routes for querying stored traffic records and uploading CSV flow batches."""

from __future__ import annotations

import io
import json
from typing import Any

import pandas as pd
from fastapi import APIRouter, File, HTTPException, Query, Request, UploadFile

from backend.database import db_session
from backend.schemas import FlowRecordOut, TrafficResponse, UploadResponse
from backend.services.prediction import ANALYST_DISCLAIMER

router = APIRouter(prefix="/api", tags=["Traffic"])


def _row_to_flow(row: Any) -> dict[str, Any]:
    return {
        "id": int(row["id"]),
        "flow_id": row["flow_id"],
        "timestamp": row["timestamp"],
        "source_ip": row["source_ip"],
        "destination_ip": row["destination_ip"],
        "protocol": row["protocol"],
        "duration_seconds": float(row["duration_seconds"]),
        "bytes_sent": float(row["bytes_sent"]),
        "bytes_received": float(row["bytes_received"]),
        "packets": float(row["packets"]),
        "destination_port": int(row["destination_port"]),
        "failed_connections": float(row["failed_connections"]),
        "unique_destinations": float(row["unique_destinations"]),
        "syn_packet_ratio": float(row["syn_packet_ratio"]),
        "prediction": row["prediction"],
        "rf_probability": float(row["rf_probability"]),
        "if_anomaly_score": float(row["if_anomaly_score"]),
        "if_is_anomaly": bool(row["if_is_anomaly"]),
        "risk_score": float(row["risk_score"]),
        "severity": row["severity"],
        "indicators": json.loads(row["indicators_json"]),
        "source": row["source"],
        "created_at": row["created_at"],
    }


@router.get("/traffic", response_model=TrafficResponse)
def get_traffic(
    request: Request,
    prediction: str | None = Query(default=None, description="Filter by normal or suspicious"),
    search: str | None = Query(default=None, description="Search by flow ID, IP, or port"),
    limit: int = Query(default=100, ge=1, le=500),
) -> TrafficResponse:
    """Return analyzed network-flow records, port distribution, and summary statistics."""
    db_path = getattr(request.app.state, "db_path", None)

    clauses: list[str] = []
    params: list[Any] = []
    if prediction and prediction.lower() in {"normal", "suspicious"}:
        clauses.append("LOWER(prediction) = LOWER(?)")
        params.append(prediction)

    if search and search.strip():
        like_term = f"%{search.strip()}%"
        clauses.append(
            "(flow_id LIKE ? OR source_ip LIKE ? OR destination_ip LIKE ? OR CAST(destination_port AS TEXT) LIKE ?)"
        )
        params.extend([like_term, like_term, like_term, like_term])

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    with db_session(db_path) as conn:
        count_row = conn.execute(
            f"SELECT COUNT(*) AS cnt FROM traffic_flows {where_sql}", params
        ).fetchone()
        rows = conn.execute(
            f"SELECT * FROM traffic_flows {where_sql} ORDER BY id DESC LIMIT ?",
            [*params, limit],
        ).fetchall()

        port_rows = conn.execute(
            """
            SELECT destination_port,
                   COUNT(*) AS total,
                   SUM(CASE WHEN prediction = 'suspicious' THEN 1 ELSE 0 END) AS suspicious
            FROM traffic_flows
            GROUP BY destination_port
            ORDER BY total DESC
            LIMIT 10
            """
        ).fetchall()

        stats_row = conn.execute(
            """
            SELECT COUNT(*) AS total_flows,
                   COALESCE(AVG(duration_seconds), 0) AS avg_duration,
                   COALESCE(SUM(bytes_sent + bytes_received), 0) AS total_bytes,
                   COALESCE(AVG(packets), 0) AS avg_packets,
                   COALESCE(SUM(CASE WHEN prediction = 'suspicious' THEN 1 ELSE 0 END), 0) AS suspicious_flows
            FROM traffic_flows
            """
        ).fetchone()

    port_distribution = [
        {
            "port": f"Port {int(r['destination_port'])}",
            "destination_port": int(r["destination_port"]),
            "total": int(r["total"]),
            "normal": int(r["total"]) - int(r["suspicious"]),
            "suspicious": int(r["suspicious"]),
        }
        for r in port_rows
    ]

    statistics = {
        "total_flows": int(stats_row["total_flows"]) if stats_row else 0,
        "suspicious_flows": int(stats_row["suspicious_flows"]) if stats_row else 0,
        "avg_duration_seconds": round(float(stats_row["avg_duration"]), 2) if stats_row else 0.0,
        "total_bytes": int(stats_row["total_bytes"]) if stats_row else 0,
        "avg_packets": round(float(stats_row["avg_packets"]), 1) if stats_row else 0.0,
    }

    return TrafficResponse(
        total_matching=int(count_row["cnt"]) if count_row else 0,
        records=[FlowRecordOut(**_row_to_flow(r)) for r in rows],
        port_distribution=port_distribution,
        statistics=statistics,
    )


@router.post("/upload", response_model=UploadResponse)
async def upload_csv(
    request: Request,
    file: UploadFile = File(...),
) -> UploadResponse:
    """Validate an uploaded CSV file, run batch inference, and store results in SQLite."""
    filename = file.filename or "uploaded.csv"
    if not filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=400,
            detail="Invalid file type. Please upload a .csv file containing network-flow records.",
        )

    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded CSV file is empty.")

    try:
        decoded = raw_bytes.decode("utf-8-sig")
        df = pd.read_csv(io.StringIO(decoded))
    except UnicodeDecodeError as exc:
        raise HTTPException(
            status_code=400, detail="Unable to decode CSV file as UTF-8."
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=400, detail=f"Failed to parse CSV file: {exc}"
        ) from exc

    if len(df) > 5000:
        raise HTTPException(
            status_code=400,
            detail="CSV upload exceeds maximum batch size of 5,000 rows per request.",
        )

    prediction_service = request.app.state.prediction_service
    try:
        analyzed = prediction_service.analyze_dataframe(
            df, source=f"csv:{filename}", persist=True
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    records = [FlowRecordOut(**item["flow_record"]) for item in analyzed]
    suspicious_count = sum(1 for r in records if r.prediction == "suspicious")
    normal_count = len(records) - suspicious_count
    alerts_created = sum(1 for item in analyzed if item["alert"] is not None)

    return UploadResponse(
        filename=filename,
        records_processed=len(records),
        normal_count=normal_count,
        suspicious_count=suspicious_count,
        alerts_created=alerts_created,
        disclaimer=ANALYST_DISCLAIMER,
        records=records[:100],
    )
