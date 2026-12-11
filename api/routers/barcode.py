"""Barcode lookup endpoint backed by Open Food Facts."""

from fastapi import APIRouter, Depends

from api.auth import get_current_user
from api.models import User
from api.services.open_food_facts import lookup_barcode

router = APIRouter(prefix="/api/barcode", tags=["barcode"])


@router.get("/{code}")
async def get_product_by_barcode(
    code: str,
    current_user: User = Depends(get_current_user),
) -> dict:
    """Look up a packaged food product by EAN/UPC barcode in Open Food Facts."""
    _ = current_user
    return await lookup_barcode(code)
