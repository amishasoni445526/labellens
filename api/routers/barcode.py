"""Barcode lookup (cached), product name search, and healthier alternatives via Open Food Facts."""

from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from api.config import get_settings
from api.database import get_db
from api.models import BarcodeCache
from api.rate_limit import client_identifier, enforce_rate_limit
from api.services.open_food_facts import (
    BARCODE_PATTERN,
    find_better_alternatives,
    lookup_barcode,
    search_products_by_name,
)

router = APIRouter(prefix="/api/barcode", tags=["barcode"])

CACHE_TTL = timedelta(days=7)


@router.get("/search")
async def search_products(
    request: Request,
    q: str = Query(..., min_length=2, max_length=100),
    limit: int = Query(default=10, ge=1, le=20),
    db: Session = Depends(get_db),
) -> dict:
    """Search Open Food Facts products by name (works for logged-in users and guest quick scans)."""
    settings = get_settings()
    enforce_rate_limit(
        db,
        f"barcode:{client_identifier(request)}",
        max_requests=settings.rate_limit_barcode_per_hour,
        window_seconds=3600,
    )
    items = await search_products_by_name(q, limit=limit)
    return {"query": q.strip(), "results": items}


@router.get("/alternatives")
async def get_alternatives(
    request: Request,
    product_name: str = Query(default="", max_length=200),
    category: str = Query(default="", max_length=120),
    exclude_barcode: str = Query(default="", max_length=20),
    db: Session = Depends(get_db),
) -> dict:
    """Suggest higher-scoring (A/B) product alternatives from Open Food Facts."""
    settings = get_settings()
    enforce_rate_limit(
        db,
        f"barcode:{client_identifier(request)}",
        max_requests=settings.rate_limit_barcode_per_hour,
        window_seconds=3600,
    )
    cats = [category] if category else []
    alts = await find_better_alternatives(
        categories_tags=cats,
        product_name=product_name,
        exclude_barcode=exclude_barcode,
    )
    return {"alternatives": alts}


@router.get("/{code}")
async def get_product_by_barcode(
    code: str,
    request: Request,
    refresh: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> dict:
    """Look up a packaged food product by EAN/UPC barcode with DB caching."""
    settings = get_settings()
    enforce_rate_limit(
        db,
        f"barcode:{client_identifier(request)}",
        max_requests=settings.rate_limit_barcode_per_hour,
        window_seconds=3600,
    )

    cleaned = code.strip()
    if BARCODE_PATTERN.match(cleaned) and not refresh:
        cached = db.get(BarcodeCache, cleaned)
        if cached and cached.updated_at:
            updated = cached.updated_at
            if updated.tzinfo is None:
                updated = updated.replace(tzinfo=timezone.utc)
            if datetime.now(timezone.utc) - updated < CACHE_TTL and cached.payload_json:
                return {**cached.payload_json, "cached": True}

    data = await lookup_barcode(cleaned)

    if BARCODE_PATTERN.match(cleaned):
        existing = db.get(BarcodeCache, cleaned)
        if existing:
            existing.payload_json = data
            existing.updated_at = datetime.now(timezone.utc)
        else:
            db.add(BarcodeCache(barcode=cleaned, payload_json=data))
        db.commit()

    return {**data, "cached": False}
