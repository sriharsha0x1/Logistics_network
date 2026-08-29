from fastapi import APIRouter

from app.db import check_connectivity

router = APIRouter()


@router.get("/health")
def health_check():
    db_status = check_connectivity()
    status = "ok" if db_status.get("connected") else "degraded"
    return {"status": status, "database": db_status}
