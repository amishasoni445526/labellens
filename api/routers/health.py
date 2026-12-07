"""Health-check endpoint for deployment and local verification."""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from api.database import get_db

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)) -> dict[str, str]:
    """Return service and database connectivity status."""
    db.execute(text("SELECT 1"))
    return {"status": "ok", "service": "ai-product-label-analyzer", "database": "connected"}
