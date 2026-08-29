from fastapi import APIRouter, HTTPException

from app.models import DisruptionRequest, DisruptionResponse
from app.services.graph_service import DatabaseError, analyze_disruption

router = APIRouter()


@router.post("/disruptions/analyze", response_model=DisruptionResponse)
def disruption_analyze(body: DisruptionRequest):
    try:
        return analyze_disruption(body.hub_id)
    except DatabaseError as exc:
        status = 404 if "not found" in exc.message.lower() else 503
        raise HTTPException(
            status_code=status,
            detail={"error": exc.message, "detail": exc.detail},
        ) from exc
