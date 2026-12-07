"""Health-check endpoint for deployment and local verification."""

from fastapi import APIRouter

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health_check() -> dict[str, str]:
    """Return service status for Vercel health checks."""
    return {"status": "ok", "service": "ai-product-label-analyzer"}
