"""Daily intake & macro log endpoints + 7-day Weekly Nutrition Digest."""

from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from api.auth import get_current_user
from api.database import get_db
from api.models import IntakeLogEntry, Scan, User
from api.schemas import (
    DailyLogResponseOut,
    IntakeLogCreatePayload,
    IntakeLogOut,
    WeeklyDigestOut,
)
from api.services.scoring import compute_daily_budget

router = APIRouter(prefix="/api/log", tags=["intake-log"])


def _today_key() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _budget_for_user(user: User) -> dict[str, float]:
    return compute_daily_budget(
        weight_kg=user.weight_kg,
        height_cm=user.height_cm,
        gender=user.gender,
        fitness_goal=user.fitness_goal,
        medical_conditions=list(user.medical_conditions_json or []),
        age=getattr(user, "age", None),
        activity_level=getattr(user, "activity_level", "lightly_active") or "lightly_active",
        daily_calorie_override=getattr(user, "daily_calorie_override", None),
        water_target_l=getattr(user, "water_target_l", None),
    )


def _entry_to_out(entry: IntakeLogEntry) -> IntakeLogOut:
    return IntakeLogOut(
        id=entry.id,
        scan_id=entry.scan_id,
        product_name=entry.product_name,
        day_key=entry.day_key,
        grams=entry.grams,
        calories_kcal=round(entry.calories_kcal, 1),
        protein_g=round(entry.protein_g, 1),
        sugars_g=round(entry.sugars_g, 1),
        sodium_mg=round(entry.sodium_mg, 1),
        sat_fat_g=round(entry.sat_fat_g, 1),
        fibre_g=round(entry.fibre_g, 1),
        logged_at=entry.logged_at,
    )


@router.get("/summary/weekly", response_model=WeeklyDigestOut)
def get_weekly_digest(
    end_day: str = Query(default="", pattern=r"^(\d{4}-\d{2}-\d{2})?$"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WeeklyDigestOut:
    """Return 7-day intake averages and scan verdict counts ending on end_day (client local date)."""
    try:
        anchor = datetime.strptime(end_day, "%Y-%m-%d").replace(tzinfo=timezone.utc) if end_day else datetime.now(timezone.utc)
    except ValueError:
        anchor = datetime.now(timezone.utc)

    day_keys = [(anchor - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(6, -1, -1)]
    entries = db.scalars(
        select(IntakeLogEntry).where(
            IntakeLogEntry.user_id == current_user.id,
            IntakeLogEntry.day_key.in_(day_keys),
        )
    ).all()

    by_day: dict[str, dict[str, float]] = {
        k: {"calories_kcal": 0.0, "protein_g": 0.0, "sugars_g": 0.0, "sodium_mg": 0.0}
        for k in day_keys
    }
    for e in entries:
        if e.day_key in by_day:
            by_day[e.day_key]["calories_kcal"] += e.calories_kcal
            by_day[e.day_key]["protein_g"] += e.protein_g
            by_day[e.day_key]["sugars_g"] += e.sugars_g
            by_day[e.day_key]["sodium_mg"] += e.sodium_mg

    days_out = [
        {"day_key": k, **{m: round(v, 1) for m, v in by_day[k].items()}}
        for k in day_keys
    ]
    logged_days = [d for d in days_out if d["calories_kcal"] > 0 or d["protein_g"] > 0]
    denom = len(logged_days) or 1
    averages = {
        m: round(sum(d[m] for d in logged_days) / denom, 1)
        for m in ("calories_kcal", "protein_g", "sugars_g", "sodium_mg")
    }

    week_start = anchor - timedelta(days=6)
    recent_scans = db.scalars(
        select(Scan).where(Scan.user_id == current_user.id, Scan.created_at >= week_start)
    ).all()
    verdicts = {"Safe": 0, "Limit": 0, "Avoid": 0}
    scores: list[int] = []
    for s in recent_scans:
        v = (s.health_report_json or {}).get("verdict")
        if v in verdicts:
            verdicts[v] += 1
        if s.score_numeric is not None:
            scores.append(s.score_numeric)

    return WeeklyDigestOut(
        days=days_out,
        averages=averages,
        scan_verdicts=verdicts,
        total_scans_7d=len(recent_scans),
        avg_score_7d=round(sum(scores) / len(scores), 1) if scores else None,
        budget=_budget_for_user(current_user),
    )


@router.get("", response_model=DailyLogResponseOut)
def get_daily_log(
    day: str = Query(default="", pattern=r"^(\d{4}-\d{2}-\d{2})?$"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DailyLogResponseOut:
    """Return intake entries, totals, and personalized daily budget for a given day."""
    day_key = day or _today_key()
    entries = db.scalars(
        select(IntakeLogEntry)
        .where(IntakeLogEntry.user_id == current_user.id, IntakeLogEntry.day_key == day_key)
        .order_by(IntakeLogEntry.logged_at.desc())
    ).all()

    totals = {
        "calories_kcal": round(sum(e.calories_kcal for e in entries), 1),
        "protein_g": round(sum(e.protein_g for e in entries), 1),
        "sugars_g": round(sum(e.sugars_g for e in entries), 1),
        "sodium_mg": round(sum(e.sodium_mg for e in entries), 1),
        "sat_fat_g": round(sum(e.sat_fat_g for e in entries), 1),
        "fibre_g": round(sum(e.fibre_g for e in entries), 1),
    }
    return DailyLogResponseOut(
        day_key=day_key,
        entries=[_entry_to_out(e) for e in entries],
        totals=totals,
        budget=_budget_for_user(current_user),
    )


@router.post("", response_model=IntakeLogOut, status_code=status.HTTP_201_CREATED)
def add_intake_entry(
    body: IntakeLogCreatePayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IntakeLogOut:
    """Log a consumed serving; auto-scales per-100g macros when scan_id is provided."""
    day_key = body.day_key or _today_key()
    ratio = body.grams / 100.0

    calories = body.calories_kcal
    protein = body.protein_g
    sugars = body.sugars_g
    sodium = body.sodium_mg
    sat_fat = body.sat_fat_g
    fibre = body.fibre_g
    product_name = body.product_name.strip()

    if body.scan_id:
        scan = db.scalar(
            select(Scan).where(Scan.id == body.scan_id, Scan.user_id == current_user.id)
        )
        if not scan:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan not found.")
        product_name = product_name or scan.product_name
        per_100g = (scan.score_breakdown_json or {}).get("per_100g") or {}
        if calories is None and per_100g.get("energy_kj") is not None:
            calories = (per_100g["energy_kj"] / 4.184) * ratio
        if protein is None and per_100g.get("protein_g") is not None:
            protein = per_100g["protein_g"] * ratio
        if sugars is None and per_100g.get("sugars_g") is not None:
            sugars = per_100g["sugars_g"] * ratio
        if sodium is None and per_100g.get("salt_g") is not None:
            sodium = per_100g["salt_g"] * 400.0 * ratio
        if sat_fat is None and per_100g.get("saturated_fat_g") is not None:
            sat_fat = per_100g["saturated_fat_g"] * ratio
        if fibre is None and per_100g.get("fibre_g") is not None:
            fibre = per_100g["fibre_g"] * ratio

    entry = IntakeLogEntry(
        user_id=current_user.id,
        scan_id=body.scan_id,
        product_name=product_name,
        day_key=day_key,
        grams=body.grams,
        calories_kcal=float(calories or 0.0),
        protein_g=float(protein or 0.0),
        sugars_g=float(sugars or 0.0),
        sodium_mg=float(sodium or 0.0),
        sat_fat_g=float(sat_fat or 0.0),
        fibre_g=float(fibre or 0.0),
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return _entry_to_out(entry)


@router.delete("/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_intake_entry(
    entry_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    entry = db.scalar(
        select(IntakeLogEntry).where(
            IntakeLogEntry.id == entry_id, IntakeLogEntry.user_id == current_user.id
        )
    )
    if not entry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Log entry not found.")
    db.delete(entry)
    db.commit()
