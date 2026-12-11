"""SQLite database initialization and connection helpers."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from backend.config import settings


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """Open a SQLite connection with row factory enabled."""
    target_path = db_path or settings.SQLITE_DB_PATH
    target_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def db_session(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    """Context manager that commits on success and rolls back on exception."""
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path | None = None) -> None:
    """Create database tables and indexes if they do not exist."""
    with db_session(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS traffic_flows (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                flow_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                source_ip TEXT NOT NULL,
                destination_ip TEXT NOT NULL,
                protocol TEXT NOT NULL,
                duration_seconds REAL NOT NULL,
                bytes_sent REAL NOT NULL,
                bytes_received REAL NOT NULL,
                packets REAL NOT NULL,
                destination_port INTEGER NOT NULL,
                failed_connections REAL NOT NULL,
                unique_destinations REAL NOT NULL,
                syn_packet_ratio REAL NOT NULL,
                prediction TEXT NOT NULL,
                rf_probability REAL NOT NULL,
                if_anomaly_score REAL NOT NULL,
                if_is_anomaly INTEGER NOT NULL,
                risk_score REAL NOT NULL,
                severity TEXT NOT NULL,
                indicators_json TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT 'api',
                created_at TEXT NOT NULL
            );
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                flow_record_id INTEGER,
                flow_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                source_ip TEXT NOT NULL,
                destination_ip TEXT NOT NULL,
                destination_port INTEGER NOT NULL,
                severity TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Open',
                risk_score REAL NOT NULL,
                rf_probability REAL NOT NULL,
                if_anomaly_score REAL NOT NULL,
                summary TEXT NOT NULL,
                indicators_json TEXT NOT NULL,
                model_agreement TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (flow_record_id) REFERENCES traffic_flows(id) ON DELETE CASCADE
            );
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_flows_prediction ON traffic_flows(prediction);"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_alerts_severity ON alerts(severity);"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_alerts_status ON alerts(status);"
        )
