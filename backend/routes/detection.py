"""Route for single-flow threat detection and explanation."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from backend.schemas import DetectionResponse, FlowInput

router = APIRouter(prefix="/api", tags=["Detection"])


@router.post("/detect", response_model=DetectionResponse)
def detect_flow(request: Request, payload: FlowInput) -> DetectionResponse:
    """Classify a single network-flow record and return risk categorization."""
    prediction_service = request.app.state.prediction_service
    try:
        result = prediction_service.analyze_single_flow(payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return DetectionResponse(**result)
