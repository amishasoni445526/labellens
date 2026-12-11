"""Groq Vision OCR endpoint for packaged food label images."""

from fastapi import APIRouter, Depends, File, UploadFile

from api.auth import get_current_user
from api.models import User
from api.services.groq_ocr import extract_label_with_groq

router = APIRouter(prefix="/api/ocr", tags=["ocr"])


@router.post("/extract")
async def extract_label_ocr(
    image: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Extract structured ingredients, nutrition, and serving size using Groq Vision OCR."""
    _ = current_user
    image_bytes = await image.read()
    return extract_label_with_groq(image_bytes)
