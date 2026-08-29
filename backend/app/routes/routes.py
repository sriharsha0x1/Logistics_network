from fastapi import APIRouter, HTTPException

from app.models import RouteRecommendRequest, RouteRecommendResponse
from app.services.graph_service import DatabaseError, recommend_routes

router = APIRouter()


@router.post("/routes/recommend", response_model=RouteRecommendResponse)
def route_recommend(body: RouteRecommendRequest):
    try:
        return recommend_routes(body.origin_hub_id, body.destination_hub_id)
    except DatabaseError as exc:
        raise HTTPException(
            status_code=503,
            detail={"error": exc.message, "detail": exc.detail},
        ) from exc
