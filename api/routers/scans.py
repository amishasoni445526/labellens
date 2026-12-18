"""Scan creation, guest quick scan, Blob cleanup, scoring, allergens, edit, Q&A, history & compare."""

import csv
from io import StringIO
import json
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import Response
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from api.auth import get_current_user
from api.config import get_settings
from api.database import get_db
from api.models import FamilyProfile, IngredientKnowledge, Scan, ScanIngredient, User
from api.rate_limit import client_identifier, enforce_rate_limit
from api.schemas import (
    AllergenHit,
    CompareResponseOut,
    CustomHealthReportOut,
    FamilyVerdictOut,
    IngredientExplanationOut,
    NutritionInput,
    ScanAskPayload,
    ScanCreatePayload,
    ScanDetailOut,
    ScanSummaryOut,
    ScanUpdatePayload,
)
from api.services.allergens import analyze_dietary_and_processing, detect_allergens
from api.services.blob_storage import delete_blob_image, validate_and_upload_image
from api.services.health_advisor import (
    answer_product_question,
    build_shopping_links,
    generate_custom_health_report,
)
from api.services.knowledge_seed import lookup_seed_knowledge, normalize_ingredient_name
from api.services.open_food_facts import find_better_alternatives
from api.services.scoring import calculate_nutrition_score, compute_daily_budget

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
                explanation="Not yet in our dictionary. Click Explain Unknown Ingredients to analyze.",
                health_concerns="Not yet analyzed.",
                source="pending",
                known=False,
            )
        )

    return explanations, list(dict.fromkeys(unknown))


def _compute_family_verdicts(
    db: Session,
    user: User,
    product_name: str,
    ingredients: list[str],
    score_result: dict,
    allergens: list[AllergenHit],
) -> list[FamilyVerdictOut]:
    profiles = db.scalars(
        select(FamilyProfile)
        .where(FamilyProfile.user_id == user.id)
        .order_by(FamilyProfile.created_at.asc())
    ).all()
    if not profiles:
        return []

    verdicts: list[FamilyVerdictOut] = []
    for fp in profiles:
        override = {
            "name": fp.name,
            "gender": fp.gender,
            "weight_kg": fp.weight_kg,
            "height_cm": fp.height_cm,
            "fitness_goal": fp.fitness_goal,
            "medical_conditions": list(fp.medical_conditions_json or []),
            "dietary_preferences": list(fp.dietary_preferences_json or []),
            "custom_avoid_ingredients": list(fp.custom_avoid_json or []),
            "custom_health_notes": fp.custom_health_notes or "",
        }
        rep = generate_custom_health_report(
            user=user,
            product_name=product_name,
            ingredients=ingredients,
            score_result=score_result,
            allergens=allergens,
            profile_override=override,
            use_ai=False,
        )
        verdicts.append(
            FamilyVerdictOut(
                profile_id=fp.id,
                name=fp.name,
                relationship_label=fp.relationship_label,
                verdict=rep.verdict,
                headline=rep.headline,
                safe_serving_grams=rep.safe_serving_grams,
                top_reason=rep.condition_impacts[0] if rep.condition_impacts else "",
            )
        )
    return verdicts


def _scan_to_detail(db: Session, scan: Scan, user: User | None = None) -> ScanDetailOut:
    raw_ingredients = [item.raw_name for item in scan.ingredients]
    explanations, unknown = _resolve_ingredients(db, raw_ingredients)
    allergens = [AllergenHit(**hit) for hit in (scan.allergens_json or [])]
    off_meta = dict(scan.off_meta_json or {})
    off_tags = off_meta.get("ingredients_analysis_tags") or []
    dietary_analysis = analyze_dietary_and_processing(
        raw_ingredients, raw_text=scan.raw_text, off_tags=off_tags
    )

    owner = user or scan.user
    daily_budget = compute_daily_budget(
        weight_kg=owner.weight_kg if owner else None,
        height_cm=owner.height_cm if owner else None,
        gender=owner.gender if owner else "prefer_not_to_say",
        fitness_goal=owner.fitness_goal if owner else "general_wellness",
        medical_conditions=list(owner.medical_conditions_json or []) if owner else [],
    )
    report_is_personalized = bool((scan.health_report_json or {}).get("is_personalized", True))
    family_verdicts = (
        _compute_family_verdicts(
            db,
            owner,
            scan.product_name,
            raw_ingredients,
            scan.score_breakdown_json or {},
            allergens,
        )
        if owner and report_is_personalized
        else []
    )

    return ScanDetailOut(
        id=scan.id,
        product_name=scan.product_name,
        product_category=scan.product_category or "general",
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
        off_meta=off_meta,
        dietary_analysis=dietary_analysis,
        family_verdicts=family_verdicts,
        daily_budget=daily_budget,
        is_favorite=bool(scan.is_favorite),
        tags=list(scan.tags_json or []),
        disclaimer=DISCLAIMER_TEXT,
        created_at=scan.created_at,
    )


@router.post("/quick", response_model=ScanDetailOut)
def quick_guest_scan(
    parsed: ScanCreatePayload,
    request: Request,
    db: Session = Depends(get_db),
) -> ScanDetailOut:
    """Analyze a label instantly without signing in (does not persist to history)."""
    from datetime import datetime, timezone

    settings = get_settings()
    enforce_rate_limit(
        db,
        f"quick:{client_identifier(request)}",
        max_requests=settings.rate_limit_scans_per_hour,
        window_seconds=3600,
    )

    score_result = calculate_nutrition_score(
        parsed.nutrition, parsed.serving_size, parsed.product_category
    )
    allergens = detect_allergens(
        parsed.ingredients,
        raw_text=parsed.raw_text,
        extra_ai_allergens=parsed.extra_ai_allergens,
    )
    health_report = generate_custom_health_report(
        user=None,
        product_name=parsed.product_name.strip(),
        ingredients=parsed.ingredients,
        score_result=score_result,
        allergens=allergens,
        use_ai=False,
    )
    explanations, unknown = _resolve_ingredients(db, parsed.ingredients)
    off_tags = (parsed.off_meta or {}).get("ingredients_analysis_tags") or []
    dietary_analysis = analyze_dietary_and_processing(
        parsed.ingredients, raw_text=parsed.raw_text, off_tags=off_tags
    )

    return ScanDetailOut(
        id="guest-preview",
        product_name=parsed.product_name.strip(),
        product_category=parsed.product_category,
        image_url=parsed.product_image_url if parsed.product_image_url.startswith("http") else "",
        raw_text=parsed.raw_text,
        ocr_confidence=parsed.ocr_confidence,
        serving_size=parsed.serving_size.strip(),
        nutrition=parsed.nutrition.model_dump(),
        score_numeric=score_result["score_numeric"],
        score_grade=score_result["score_grade"],
        score_breakdown=score_result,
        allergens=allergens,
        ingredients=explanations,
        unknown_ingredients=unknown,
        health_report=health_report,
        off_meta=parsed.off_meta or {},
        dietary_analysis=dietary_analysis,
        family_verdicts=[],
        daily_budget=compute_daily_budget(),
        is_favorite=False,
        tags=[],
        disclaimer=DISCLAIMER_TEXT,
        created_at=datetime.now(timezone.utc),
    )


@router.post("", response_model=ScanDetailOut, status_code=status.HTTP_201_CREATED)
async def create_scan(
    request: Request,
    payload: str = Form(...),
    image: UploadFile | None = File(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScanDetailOut:
    """Validate uploaded label image + extracted OCR/barcode data, compute score & allergens, and persist."""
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
    elif parsed.product_image_url and parsed.product_image_url.startswith(("https://", "http://")):
        image_url = parsed.product_image_url.strip()[:1000]

    score_result = calculate_nutrition_score(
        parsed.nutrition, parsed.serving_size, parsed.product_category
    )
    allergens = detect_allergens(
        parsed.ingredients,
        raw_text=parsed.raw_text,
        extra_ai_allergens=parsed.extra_ai_allergens,
        custom_avoid_terms=list(current_user.custom_avoid_json or []) if parsed.use_personalized_health else (),
    )
    health_report = generate_custom_health_report(
        user=current_user,
        product_name=parsed.product_name.strip(),
        ingredients=parsed.ingredients,
        score_result=score_result,
        allergens=allergens,
        use_personalized=parsed.use_personalized_health,
        serving_size=parsed.serving_size.strip(),
    )

    clean_tags = list(dict.fromkeys([t.strip() for t in parsed.tags if t.strip()]))[:15]

    scan = Scan(
        user_id=current_user.id,
        product_name=parsed.product_name.strip(),
        product_category=parsed.product_category,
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
        off_meta_json=parsed.off_meta or {},
        is_favorite=False,
        tags_json=clean_tags,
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
    return _scan_to_detail(db, scan, current_user)


@router.get("", response_model=list[ScanSummaryOut])
def list_scans(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    q: str = Query(default="", max_length=100),
    grade: str = Query(default="", max_length=4),
    verdict: str = Query(default="", max_length=16),
    favorites_only: bool = Query(default=False),
    tag: str = Query(default="", max_length=40),
    allergen_free: str = Query(default="", max_length=40),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ScanSummaryOut]:
    """List past scans belonging to the authenticated user with search & filter support."""
    query_stmt = select(Scan).where(Scan.user_id == current_user.id)
    if favorites_only:
        query_stmt = query_stmt.where(Scan.is_favorite.is_(True))
    if grade.strip():
        query_stmt = query_stmt.where(Scan.score_grade == grade.strip().upper())

    scans = db.scalars(query_stmt.order_by(Scan.created_at.desc())).all()

    q_lower = q.strip().lower()
    verdict_lower = verdict.strip().lower()
    tag_lower = tag.strip().lower()
    allergen_lower = allergen_free.strip().lower()

    results: list[ScanSummaryOut] = []
    for s in scans:
        if q_lower:
            in_name = q_lower in (s.product_name or "").lower()
            in_raw = q_lower in (s.raw_text or "").lower()
            if not (in_name or in_raw):
                continue
        rep_verdict = (s.health_report_json or {}).get("verdict")
        if verdict_lower and (rep_verdict or "").lower() != verdict_lower:
            continue
        tags_list = list(s.tags_json or [])
        if tag_lower and not any(t.lower() == tag_lower for t in tags_list):
            continue
        allergens = [AllergenHit(**hit) for hit in (s.allergens_json or [])]
        if allergen_lower and any(allergen_lower in a.allergen.lower() for a in allergens):
            continue

        nova = (s.off_meta_json or {}).get("nova_group")
        results.append(
            ScanSummaryOut(
                id=s.id,
                product_name=s.product_name,
                product_category=s.product_category or "general",
                image_url=s.image_url,
                score_numeric=s.score_numeric,
                score_grade=s.score_grade,
                verdict=rep_verdict,
                ocr_confidence=s.ocr_confidence,
                allergens=allergens,
                is_favorite=bool(s.is_favorite),
                tags=tags_list,
                nova_group=nova if nova in (1, 2, 3, 4) else None,
                created_at=s.created_at,
            )
        )

    return results[offset : offset + limit]


@router.get("/export/csv")
def export_scans_csv(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Export all of the authenticated user's scans as a downloadable CSV file."""
    scans = db.scalars(
        select(Scan).where(Scan.user_id == current_user.id).order_by(Scan.created_at.desc())
    ).all()
    buf = StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "Date", "Product Name", "Category", "Grade", "Score", "Verdict",
        "Serving Size", "Energy kJ/100g", "Sugars g/100g", "Sat Fat g/100g",
        "Salt g/100g", "Fibre g/100g", "Protein g/100g", "Allergens", "Favorite",
    ])
    for s in scans:
        per100 = (s.score_breakdown_json or {}).get("per_100g") or {}
        allergens = ", ".join(h.get("allergen", "") for h in (s.allergens_json or []))
        writer.writerow([
            s.created_at.strftime("%Y-%m-%d"),
            s.product_name,
            s.product_category or "general",
            s.score_grade,
            "" if s.score_numeric is None else s.score_numeric,
            (s.health_report_json or {}).get("verdict", ""),
            s.serving_size,
            per100.get("energy_kj", ""),
            per100.get("sugars_g", ""),
            per100.get("saturated_fat_g", ""),
            per100.get("salt_g", ""),
            per100.get("fibre_g", ""),
            per100.get("protein_g", ""),
            allergens,
            "Yes" if s.is_favorite else "No",
        ])

    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="labellens-history.csv"'},
    )


@router.get("/compare", response_model=CompareResponseOut)
def compare_scans(
    ids: str = Query(..., description="Comma-separated list of 2 or 3 scan IDs"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CompareResponseOut:
    """Return 2 to 3 user-owned scans for side-by-side comparison."""
    scan_ids = list(dict.fromkeys([s.strip() for s in ids.split(",") if s.strip()]))
    if len(scan_ids) < 2 or len(scan_ids) > 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide 2 or 3 distinct scan IDs separated by commas.",
        )

    rows = db.scalars(
        select(Scan).where(Scan.user_id == current_user.id, Scan.id.in_(scan_ids))
    ).all()
    by_id = {row.id: row for row in rows}
    if len(by_id) != len(scan_ids):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="One or more scans were not found for your account.",
        )

    return CompareResponseOut(
        scans=[_scan_to_detail(db, by_id[sid], current_user) for sid in scan_ids]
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
    return _scan_to_detail(db, scan, current_user)


@router.patch("/{scan_id}", response_model=ScanDetailOut)
def update_scan(
    scan_id: str,
    updates: ScanUpdatePayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScanDetailOut:
    """Edit scan fields, toggle favorite/tags, or re-run health report for the current user profile."""
    scan = db.scalar(
        select(Scan).where(Scan.id == scan_id, Scan.user_id == current_user.id)
    )
    if not scan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan not found.")

    should_rescore = False
    if updates.product_name is not None:
        scan.product_name = updates.product_name.strip()
        should_rescore = True
    if updates.product_category is not None:
        scan.product_category = updates.product_category
        should_rescore = True
    if updates.serving_size is not None:
        scan.serving_size = updates.serving_size.strip()
        should_rescore = True
    if updates.nutrition is not None:
        scan.nutrition_json = updates.nutrition.model_dump()
        should_rescore = True
    if updates.is_favorite is not None:
        scan.is_favorite = updates.is_favorite
    if updates.tags is not None:
        scan.tags_json = list(dict.fromkeys([t.strip() for t in updates.tags if t.strip()]))[:15]

    if updates.ingredients is not None:
        for old in list(scan.ingredients):
            db.delete(old)
        db.flush()
        for idx, raw_ing in enumerate(updates.ingredients):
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
        db.flush()
        db.refresh(scan)
        should_rescore = True

    if should_rescore or updates.reanalyze_health or updates.use_personalized_health is not None:
        current_pref = bool((scan.health_report_json or {}).get("is_personalized", True))
        use_personalized = (
            updates.use_personalized_health
            if updates.use_personalized_health is not None
            else current_pref
        )
        nutrition_obj = NutritionInput(**(scan.nutrition_json or {}))
        score_result = calculate_nutrition_score(
            nutrition_obj, scan.serving_size, scan.product_category or "general"
        )
        raw_ings = [item.raw_name for item in scan.ingredients]
        allergens = detect_allergens(
            raw_ings,
            raw_text=scan.raw_text,
            custom_avoid_terms=list(current_user.custom_avoid_json or []) if use_personalized else (),
        )
        health_report = generate_custom_health_report(
            user=current_user,
            product_name=scan.product_name,
            ingredients=raw_ings,
            score_result=score_result,
            allergens=allergens,
            use_personalized=use_personalized,
            serving_size=scan.serving_size,
        )
        scan.score_numeric = score_result["score_numeric"]
        scan.score_grade = score_result["score_grade"]
        scan.score_breakdown_json = score_result
        scan.allergens_json = [hit.model_dump() for hit in allergens]
        scan.health_report_json = health_report.model_dump()

    db.commit()
    db.refresh(scan)
    return _scan_to_detail(db, scan, current_user)


@router.get("/{scan_id}/alternatives")
async def get_scan_alternatives(
    scan_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Fetch higher-scoring alternatives filtered for the user's profile, with shopping search links."""
    scan = db.scalar(
        select(Scan).where(Scan.id == scan_id, Scan.user_id == current_user.id)
    )
    if not scan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan not found.")
    off_meta = scan.off_meta_json or {}
    is_personalized = bool((scan.health_report_json or {}).get("is_personalized", True))
    raw_alts = await find_better_alternatives(
        categories_tags=off_meta.get("categories_tags") or [],
        product_name=scan.product_name,
        exclude_barcode=str(off_meta.get("barcode") or ""),
        limit=10,
    )

    conditions = [c.lower() for c in (current_user.medical_conditions_json or [])] if is_personalized else []
    diet_prefs = [d.lower() for d in (current_user.dietary_preferences_json or [])] if is_personalized else []

    filtered: list[dict] = []
    for alt in raw_alts:
        atags = set(alt.get("allergens_tags") or [])
        itags = set(alt.get("ingredients_analysis_tags") or [])
        if any("celiac" in c or "gluten" in c for c in conditions) and any("gluten" in t or "wheat" in t for t in atags):
            continue
        if any("lactose" in c for c in conditions) and any("milk" in t for t in atags):
            continue
        if any("nut" in c or "peanut" in c for c in conditions) and any("nut" in t or "peanut" in t for t in atags):
            continue
        if "vegan" in diet_prefs and "en:non-vegan" in itags:
            continue
        if "vegetarian" in diet_prefs and "en:non-vegetarian" in itags:
            continue
        if "palm_oil_free" in diet_prefs and "en:palm-oil" in itags:
            continue
        filtered.append({**alt, "links": build_shopping_links(alt["product_name"])})
        if len(filtered) >= 4:
            break

    return {"alternatives": filtered}


@router.post("/{scan_id}/ask")
def ask_about_scan(
    scan_id: str,
    body: ScanAskPayload,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """Answer a question about this specific scanned product grounded in its data & profile."""
    settings = get_settings()
    enforce_rate_limit(
        db,
        f"ai:{client_identifier(request, current_user.id)}",
        max_requests=settings.rate_limit_ai_per_hour,
        window_seconds=3600,
    )
    scan = db.scalar(
        select(Scan).where(Scan.id == scan_id, Scan.user_id == current_user.id)
    )
    if not scan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan not found.")
    return answer_product_question(
        user=current_user,
        question=body.question,
        product_name=scan.product_name,
        ingredients=[i.raw_name for i in scan.ingredients],
        score_breakdown=scan.score_breakdown_json or {},
        allergens=list(scan.allergens_json or []),
        health_report=dict(scan.health_report_json or {}),
    )


@router.delete("/{scan_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_scan(
    scan_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Delete a scan owned by the current user and best-effort delete its Blob image."""
    scan = db.scalar(
        select(Scan).where(Scan.id == scan_id, Scan.user_id == current_user.id)
    )
    if not scan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan not found.")
    image_url = scan.image_url
    db.delete(scan)
    db.commit()
    delete_blob_image(image_url)
