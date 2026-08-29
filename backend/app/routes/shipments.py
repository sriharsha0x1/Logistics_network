from fastapi import APIRouter, HTTPException, Query

from app.models import ShipmentDetailResponse, ShipmentSearchResult
from app.services.graph_service import DatabaseError, get_shipment_detail, search_shipments

router = APIRouter()


@router.get("/shipments/search", response_model=list[ShipmentSearchResult])
def shipment_search(q: str = Query(..., min_length=1)):
    try:
        return search_shipments(q)
    except DatabaseError as exc:
        raise HTTPException(
            status_code=503,
            detail={"error": exc.message, "detail": exc.detail},
        ) from exc


@router.get("/shipments/{shipment_id}", response_model=ShipmentDetailResponse)
def shipment_detail(shipment_id: str):
    try:
        detail = get_shipment_detail(shipment_id)
    except DatabaseError as exc:
        raise HTTPException(
            status_code=503,
            detail={"error": exc.message, "detail": exc.detail},
        ) from exc

    if not detail:
        raise HTTPException(status_code=404, detail={"error": "Shipment not found"})
    return detail
