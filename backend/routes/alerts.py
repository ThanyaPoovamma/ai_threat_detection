"""Routes for retrieving and updating suspicious-indicator alerts."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Request

from backend.schemas import AlertOut, AlertsResponse, AlertUpdateRequest

router = APIRouter(prefix="/api", tags=["Alerts"])


@router.get("/alerts", response_model=AlertsResponse)
def get_alerts(
    request: Request,
    severity: str | None = Query(default=None, description="Filter by Low, Medium, or High"),
    status: str | None = Query(default=None, description="Filter by alert review status"),
    limit: int = Query(default=100, ge=1, le=500),
) -> AlertsResponse:
    """List persisted security alerts from SQLite."""
    alert_service = request.app.state.alert_service
    data = alert_service.list_alerts(severity=severity, status=status, limit=limit)
    return AlertsResponse(**data)


@router.patch("/alerts/{alert_id}", response_model=AlertOut)
def update_alert_status(
    request: Request, alert_id: int, payload: AlertUpdateRequest
) -> AlertOut:
    """Update analyst review status for a specific alert."""
    alert_service = request.app.state.alert_service
    updated = alert_service.update_alert_status(alert_id, payload.status)
    if updated is None:
        raise HTTPException(status_code=404, detail=f"Alert {alert_id} not found.")
    return AlertOut(**updated)
