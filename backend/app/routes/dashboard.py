from fastapi import APIRouter, HTTPException

from app.models import DashboardResponse
from app.services.graph_service import DatabaseError, get_dashboard_stats

router = APIRouter()


@router.get("/dashboard", response_model=DashboardResponse)
def dashboard():
    try:
        return get_dashboard_stats()
    except DatabaseError as exc:
        raise HTTPException(
            status_code=503,
            detail={"error": exc.message, "detail": exc.detail},
        ) from exc
