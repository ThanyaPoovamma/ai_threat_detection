"""Pydantic schemas for request validation and typed API responses."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class FlowInput(BaseModel):
    """Single network-flow payload accepted by POST /api/detect."""

    flow_id: str | None = Field(default=None, max_length=64)
    timestamp: str | None = Field(default=None, max_length=64)
    source_ip: str = Field(default="192.168.1.50", max_length=64)
    destination_ip: str = Field(default="10.0.1.25", max_length=64)
    protocol: str = Field(default="TCP", max_length=16)

    duration_seconds: float = Field(..., ge=0.0, description="Flow duration in seconds")
    bytes_sent: float = Field(..., ge=0.0, description="Outbound bytes transferred")
    bytes_received: float = Field(..., ge=0.0, description="Inbound bytes received")
    packets: float = Field(..., ge=1.0, description="Total packets in flow")
    destination_port: int = Field(
        ..., ge=1, le=65535, description="Target TCP/UDP destination port"
    )
    failed_connections: float = Field(
        ..., ge=0.0, description="Count of failed connection attempts"
    )
    unique_destinations: float = Field(
        ..., ge=1.0, description="Unique destination hosts contacted"
    )
    syn_packet_ratio: float = Field(
        ..., ge=0.0, le=1.0, description="Proportion of packets with SYN flag set"
    )


class FlowRecordOut(BaseModel):
    """Persisted and analyzed network-flow record."""

    id: int
    flow_id: str
    timestamp: str
    source_ip: str
    destination_ip: str
    protocol: str
    duration_seconds: float
    bytes_sent: float
    bytes_received: float
    packets: float
    destination_port: int
    failed_connections: float
    unique_destinations: float
    syn_packet_ratio: float
    prediction: Literal["normal", "suspicious"]
    rf_probability: float
    if_anomaly_score: float
    if_is_anomaly: bool
    risk_score: float
    severity: Literal["Low", "Medium", "High"]
    indicators: list[str]
    source: str
    created_at: str


class AlertOut(BaseModel):
    """Security indicator alert persisted in SQLite."""

    id: int
    flow_record_id: int | None
    flow_id: str
    timestamp: str
    source_ip: str
    destination_ip: str
    destination_port: int
    severity: Literal["Low", "Medium", "High"]
    status: Literal["Open", "Under Review", "Resolved", "Dismissed"]
    risk_score: float
    rf_probability: float
    if_anomaly_score: float
    summary: str
    indicators: list[str]
    model_agreement: str
    created_at: str


class AlertUpdateRequest(BaseModel):
    """Request body for updating an alert's analyst review status."""

    status: Literal["Open", "Under Review", "Resolved", "Dismissed"]


class DetectionResponse(BaseModel):
    """Response returned by POST /api/detect."""

    prediction: Literal["normal", "suspicious"]
    rf_probability: float
    if_anomaly_score: float
    if_is_anomaly: bool
    risk_score: float
    severity: Literal["Low", "Medium", "High"]
    model_agreement: str
    indicators: list[str]
    disclaimer: str
    alert_created: bool
    flow_record: FlowRecordOut
    alert: AlertOut | None = None


class UploadResponse(BaseModel):
    """Response returned by POST /api/upload."""

    filename: str
    records_processed: int
    normal_count: int
    suspicious_count: int
    alerts_created: int
    disclaimer: str
    records: list[FlowRecordOut]


class HealthResponse(BaseModel):
    """Response returned by GET /api/health."""

    status: str
    app_name: str
    version: str
    models_loaded: bool
    database_connected: bool
    total_records_in_db: int


class MetricsResponse(BaseModel):
    """Dashboard overview metrics computed dynamically from SQLite."""

    total_records: int
    normal_count: int
    suspicious_count: int
    suspicious_percentage: float
    total_alerts: int
    open_alerts: int
    severity_breakdown: dict[str, int]
    traffic_distribution: list[dict[str, Any]]
    recent_alerts: list[AlertOut]
    disclaimer: str


class TrafficResponse(BaseModel):
    """Traffic listing with computed statistics and port distribution."""

    total_matching: int
    records: list[FlowRecordOut]
    port_distribution: list[dict[str, Any]]
    statistics: dict[str, Any]


class AlertsResponse(BaseModel):
    """Alert listing with summary counts."""

    total_alerts: int
    severity_counts: dict[str, int]
    status_counts: dict[str, int]
    alerts: list[AlertOut]


class ModelPerformanceResponse(BaseModel):
    """Saved evaluation metrics distinguishing synthetic data from real traffic."""

    available: bool
    dataset_type: str
    evaluation_disclaimer: str
    trained_at: str
    total_samples: int
    train_samples: int
    test_samples: int
    class_distribution: dict[str, int]
    random_forest: dict[str, Any]
    isolation_forest: dict[str, Any]
