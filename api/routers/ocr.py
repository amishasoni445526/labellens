"""Groq Vision OCR endpoint for packaged food label images (offloads blocking SDK call to threadpool)."""

from fastapi import APIRouter, Depends, File, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from api.config import get_settings
from api.database import get_db
from api.rate_limit import client_identifier, enforce_rate_limit
from api.services.groq_ocr import extract_label_with_groq

router = APIRouter(prefix="/api/ocr", tags=["ocr"])


@router.post("/extract")
async def extract_label_ocr(
    request: Request,
    image: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> dict:
    """Extract structured ingredients, nutrition, and serving size using Groq Vision OCR."""
    settings = get_settings()
    enforce_rate_limit(
        db,
        f"ocr:{client_identifier(request)}",
        max_requests=settings.rate_limit_ocr_per_hour,
        window_seconds=3600,
    )
    image_bytes = await image.read()
    return await run_in_threadpool(extract_label_with_groq, image_bytes)
