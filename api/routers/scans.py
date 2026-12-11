"""Scan creation, Blob upload, deterministic scoring/allergen analysis, history, and comparison."""

import json
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from api.auth import get_current_user
from api.config import get_settings
from api.database import get_db
from api.models import IngredientKnowledge, Scan, ScanIngredient, User
from api.rate_limit import client_identifier, enforce_rate_limit
from api.schemas import (
    AllergenHit,
    CompareResponseOut,
    CustomHealthReportOut,
    IngredientExplanationOut,
    ScanCreatePayload,
    ScanDetailOut,
    ScanSummaryOut,
)
from api.services.allergens import detect_allergens
from api.services.blob_storage import validate_and_upload_image
from api.services.health_advisor import generate_custom_health_report
from api.services.knowledge_seed import lookup_seed_knowledge, normalize_ingredient_name
from api.services.scoring import calculate_nutrition_score

DISCLAIMER_TEXT = "Informational only, not medical advice. Always verify packaging directly for allergies or dietary needs."

router = APIRouter(prefix="/api/scans", tags=["scans"])


def _resolve_ingredients(db: Session, raw_ingredients: list[str]) -> tuple[list[IngredientExplanationOut], list[str]]:
    """Resolve ingredient explanations from Postgres cache first, then seed dictionary."""
    normalized_pairs = [(raw, normalize_ingredient_name(raw)) for raw in raw_ingredients if raw.strip()]
    norm_keys = list({norm for _, norm in normalized_pairs})

    cached_rows: dict[str, IngredientKnowledge] = {}
    if norm_keys:
        rows = db.scalars(
            select(IngredientKnowledge).where(IngredientKnowledge.normalized_name.in_(norm_keys))
        ).all()
        cached_rows = {row.normalized_name: row for row in rows}

    explanations: list[IngredientExplanationOut] = []
    unknown: list[str] = []

    for raw, norm in normalized_pairs:
        if norm in cached_rows:
            entry = cached_rows[norm]
            explanations.append(
                IngredientExplanationOut(
                    raw_name=raw,
                    normalized_name=norm,
                    display_name=entry.display_name,
                    category=entry.category,
                    explanation=entry.explanation,
                    health_concerns=entry.health_concerns,
                    source=entry.source,
                    known=True,
                )
            )
            continue

        seed = lookup_seed_knowledge(raw)
        if seed:
            explanations.append(
                IngredientExplanationOut(
                    raw_name=raw,
                    normalized_name=norm,
                    display_name=seed["display_name"],
                    category=seed["category"],
                    explanation=seed["explanation"],
                    health_concerns=seed["health_concerns"],
                    source="seed",
                    known=True,
                )
            )
            continue

        unknown.append(raw)
        explanations.append(
            IngredientExplanationOut(
                raw_name=raw,
                normalized_name=norm,
                display_name=raw,
                category="unclassified",
                explanation="Pending local AI explanation...",
                health_concerns="Not yet analyzed.",
                source="pending",
                known=False,
            )
        )

    return explanations, list(dict.fromkeys(unknown))


def _scan_to_detail(db: Session, scan: Scan) -> ScanDetailOut:
    raw_ingredients = [item.raw_name for item in scan.ingredients]
    explanations, unknown = _resolve_ingredients(db, raw_ingredients)
    allergens = [AllergenHit(**hit) for hit in (scan.allergens_json or [])]
    return ScanDetailOut(
        id=scan.id,
        product_name=scan.product_name,
        image_url=scan.image_url,
        raw_text=scan.raw_text,
        ocr_confidence=scan.ocr_confidence,
        serving_size=scan.serving_size,
        nutrition=scan.nutrition_json or {},
        score_numeric=scan.score_numeric,
        score_grade=scan.score_grade,
        score_breakdown=scan.score_breakdown_json or {},
        allergens=allergens,
        ingredients=explanations,
        unknown_ingredients=unknown,
        health_report=(
            CustomHealthReportOut(**scan.health_report_json)
            if scan.health_report_json
            else None
        ),
        disclaimer=DISCLAIMER_TEXT,
        created_at=scan.created_at,
    )


@router.post("", response_model=ScanDetailOut, status_code=status.HTTP_201_CREATED)
async def create_scan(
    request: Request,
    payload: str = Form(...),
    image: UploadFile | None = File(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScanDetailOut:
    """Validate uploaded label image + extracted OCR data, compute score & allergens, and persist."""
    settings = get_settings()
    enforce_rate_limit(
        db,
        f"scans:{client_identifier(request, current_user.id)}",
        max_requests=settings.rate_limit_scans_per_hour,
        window_seconds=3600,
    )

    try:
        parsed = ScanCreatePayload.model_validate_json(payload)
    except (ValidationError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid scan payload: {exc}",
        ) from exc

    image_url = ""
    if image is not None:
        raw_bytes = await image.read()
        image_url = validate_and_upload_image(raw_bytes, image.filename)

    score_result = calculate_nutrition_score(parsed.nutrition, parsed.serving_size)
    allergens = detect_allergens(
        parsed.ingredients,
        raw_text=parsed.raw_text,
        extra_ai_allergens=parsed.extra_ai_allergens,
    )
    health_report = generate_custom_health_report(
        user=current_user,
        product_name=parsed.product_name.strip(),
        ingredients=parsed.ingredients,
        score_result=score_result,
        allergens=allergens,
    )

    scan = Scan(
        user_id=current_user.id,
        product_name=parsed.product_name.strip(),
        image_url=image_url,
        raw_text=parsed.raw_text,
        ocr_confidence=parsed.ocr_confidence,
        serving_size=parsed.serving_size.strip(),
        nutrition_json=parsed.nutrition.model_dump(),
        score_numeric=score_result["score_numeric"],
        score_grade=score_result["score_grade"],
        score_breakdown_json=score_result,
        allergens_json=[hit.model_dump() for hit in allergens],
        health_report_json=health_report.model_dump(),
    )
    db.add(scan)
    db.flush()

    for idx, raw_ing in enumerate(parsed.ingredients):
        cleaned = raw_ing.strip()
        if not cleaned:
            continue
        db.add(
            ScanIngredient(
                scan_id=scan.id,
                raw_name=cleaned[:255],
                normalized_name=normalize_ingredient_name(cleaned)[:255],
                position=idx,
            )
        )

    db.commit()
    db.refresh(scan)
    return _scan_to_detail(db, scan)


@router.get("", response_model=list[ScanSummaryOut])
def list_scans(
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ScanSummaryOut]:
    """List past scans belonging to the authenticated user."""
    scans = db.scalars(
        select(Scan)
        .where(Scan.user_id == current_user.id)
        .order_by(Scan.created_at.desc())
        .offset(offset)
        .limit(limit)
    ).all()

    return [
        ScanSummaryOut(
            id=s.id,
            product_name=s.product_name,
            image_url=s.image_url,
            score_numeric=s.score_numeric,
            score_grade=s.score_grade,
            ocr_confidence=s.ocr_confidence,
            allergens=[AllergenHit(**hit) for hit in (s.allergens_json or [])],
            created_at=s.created_at,
        )
        for s in scans
    ]


@router.get("/compare", response_model=CompareResponseOut)
def compare_scans(
    ids: str = Query(..., description="Comma-separated pair of scan IDs"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CompareResponseOut:
    """Return two user-owned scans for side-by-side comparison."""
    scan_ids = [s.strip() for s in ids.split(",") if s.strip()]
    if len(scan_ids) != 2 or scan_ids[0] == scan_ids[1]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide exactly two distinct scan IDs separated by a comma.",
        )

    rows = db.scalars(
        select(Scan).where(Scan.user_id == current_user.id, Scan.id.in_(scan_ids))
    ).all()
    by_id = {row.id: row for row in rows}
    if len(by_id) != 2:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="One or both scans were not found for your account.",
        )

    return CompareResponseOut(
        scans=[_scan_to_detail(db, by_id[sid]) for sid in scan_ids]
    )


@router.get("/{scan_id}", response_model=ScanDetailOut)
def get_scan(
    scan_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScanDetailOut:
    """Get full details for a single scan owned by the current user."""
    scan = db.scalar(
        select(Scan).where(Scan.id == scan_id, Scan.user_id == current_user.id)
    )
    if not scan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan not found.")
    return _scan_to_detail(db, scan)


@router.delete("/{scan_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_scan(
    scan_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Delete a scan owned by the current user."""
    scan = db.scalar(
        select(Scan).where(Scan.id == scan_id, Scan.user_id == current_user.id)
    )
    if not scan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan not found.")
    db.delete(scan)
    db.commit()
