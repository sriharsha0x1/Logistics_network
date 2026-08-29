from fastapi import APIRouter, HTTPException

from app.models import NetworkResponse
from app.services.graph_service import DatabaseError, get_network_graph

router = APIRouter()


@router.get("/network", response_model=NetworkResponse)
def network():
    try:
        return get_network_graph()
    except DatabaseError as exc:
        raise HTTPException(
            status_code=503,
            detail={"error": exc.message, "detail": exc.detail},
        ) from exc
