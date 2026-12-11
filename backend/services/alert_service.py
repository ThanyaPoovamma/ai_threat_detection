"""Alert generation, formatting, and SQLite query/update service."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.database import db_session


def _row_to_alert(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": int(row["id"]),
        "flow_record_id": row["flow_record_id"],
        "flow_id": row["flow_id"],
        "timestamp": row["timestamp"],
        "source_ip": row["source_ip"],
        "destination_ip": row["destination_ip"],
        "destination_port": int(row["destination_port"]),
        "severity": row["severity"],
        "status": row["status"],
        "risk_score": float(row["risk_score"]),
        "rf_probability": float(row["rf_probability"]),
        "if_anomaly_score": float(row["if_anomaly_score"]),
        "summary": row["summary"],
        "indicators": json.loads(row["indicators_json"]),
        "model_agreement": row["model_agreement"],
        "created_at": row["created_at"],
    }


class AlertService:
    """Manages persistent alerts in SQLite with transparent review framing."""

    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path

    def create_alert_in_tx(
        self,
        conn: sqlite3.Connection,
        flow_record: dict[str, Any],
        model_agreement: str,
    ) -> dict[str, Any]:
        """Insert an alert inside an existing database transaction."""
        now_iso = datetime.now(timezone.utc).isoformat()
        severity = flow_record["severity"]
        port = flow_record["destination_port"]
        rf_pct = round(flow_record["rf_probability"] * 100.0, 1)

        summary = (
            f"{severity}-severity suspicious indicator on port {port} "
            f"(RF confidence {rf_pct}%, risk score {flow_record['risk_score']}/100). "
            "Requires human analyst review; not a confirmed attack."
        )

        cursor = conn.execute(
            """
            INSERT INTO alerts (
                flow_record_id, flow_id, timestamp, source_ip, destination_ip,
                destination_port, severity, status, risk_score, rf_probability,
                if_anomaly_score, summary, indicators_json, model_agreement, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                flow_record["id"],
                flow_record["flow_id"],
                flow_record["timestamp"],
                flow_record["source_ip"],
                flow_record["destination_ip"],
                int(port),
                severity,
                "Open",
                float(flow_record["risk_score"]),
                float(flow_record["rf_probability"]),
                float(flow_record["if_anomaly_score"]),
                summary,
                json.dumps(flow_record["indicators"]),
                model_agreement,
                now_iso,
            ),
        )
        return {
            "id": int(cursor.lastrowid),
            "flow_record_id": flow_record["id"],
            "flow_id": flow_record["flow_id"],
            "timestamp": flow_record["timestamp"],
            "source_ip": flow_record["source_ip"],
            "destination_ip": flow_record["destination_ip"],
            "destination_port": int(port),
            "severity": severity,
            "status": "Open",
            "risk_score": float(flow_record["risk_score"]),
            "rf_probability": float(flow_record["rf_probability"]),
            "if_anomaly_score": float(flow_record["if_anomaly_score"]),
            "summary": summary,
            "indicators": flow_record["indicators"],
            "model_agreement": model_agreement,
            "created_at": now_iso,
        }

    def list_alerts(
        self,
        severity: str | None = None,
        status: str | None = None,
        limit: int = 100,
    ) -> dict[str, Any]:
        """Query alerts from SQLite with optional severity and status filters."""
        clauses: list[str] = []
        params: list[Any] = []
        if severity and severity.lower() != "all":
            clauses.append("LOWER(severity) = LOWER(?)")
            params.append(severity)
        if status and status.lower() != "all":
            clauses.append("LOWER(status) = LOWER(?)")
            params.append(status)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

        with db_session(self.db_path) as conn:
            rows = conn.execute(
                f"SELECT * FROM alerts {where_sql} ORDER BY id DESC LIMIT ?",
                [*params, limit],
            ).fetchall()

            sev_rows = conn.execute(
                "SELECT severity, COUNT(*) as cnt FROM alerts GROUP BY severity"
            ).fetchall()
            status_rows = conn.execute(
                "SELECT status, COUNT(*) as cnt FROM alerts GROUP BY status"
            ).fetchall()
            total_row = conn.execute("SELECT COUNT(*) as cnt FROM alerts").fetchone()

        severity_counts = {"High": 0, "Medium": 0, "Low": 0}
        for r in sev_rows:
            severity_counts[str(r["severity"])] = int(r["cnt"])

        status_counts = {"Open": 0, "Under Review": 0, "Resolved": 0, "Dismissed": 0}
        for r in status_rows:
            status_counts[str(r["status"])] = int(r["cnt"])

        return {
            "total_alerts": int(total_row["cnt"]) if total_row else 0,
            "severity_counts": severity_counts,
            "status_counts": status_counts,
            "alerts": [_row_to_alert(row) for row in rows],
        }

    def update_alert_status(self, alert_id: int, new_status: str) -> dict[str, Any] | None:
        """Update an alert's review status in SQLite."""
        with db_session(self.db_path) as conn:
            conn.execute(
                "UPDATE alerts SET status = ? WHERE id = ?",
                (new_status, alert_id),
            )
            row = conn.execute(
                "SELECT * FROM alerts WHERE id = ?", (alert_id,)
            ).fetchone()
        return _row_to_alert(row) if row else None
