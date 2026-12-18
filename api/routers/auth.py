"""Authentication endpoints: register, login, rich health profile, data export, delete account & family profiles."""

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from api.auth import (
    clear_auth_cookie,
    create_access_token,
    get_current_user,
    hash_password,
    set_auth_cookie,
    verify_password,
)
from api.config import get_settings
from api.database import get_db
from api.models import FamilyProfile, IntakeLogEntry, Scan, User
from api.rate_limit import client_identifier, enforce_rate_limit
from api.schemas import (
    FamilyProfileOut,
    FamilyProfilePayload,
    LoginPayload,
    RegisterPayload,
    UserOut,
    UserProfileUpdate,
)
from api.services.scoring import compute_daily_budget

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _compute_bmi(weight_kg: float | None, height_cm: float | None) -> float | None:
    if not weight_kg or not height_cm or height_cm <= 0:
        return None
    h_m = height_cm / 100.0
    return round(weight_kg / (h_m * h_m), 1)


def _clean_str_list(items: list[str] | None, limit: int = 50) -> list[str]:
    if not items:
        return []
    cleaned = [s.strip() for s in items if isinstance(s, str) and s.strip()]
    return list(dict.fromkeys(cleaned))[:limit]


def _user_to_out(user: User) -> UserOut:
    conditions = list(user.medical_conditions_json or [])
    budget = compute_daily_budget(
        weight_kg=user.weight_kg,
        height_cm=user.height_cm,
        gender=user.gender,
        fitness_goal=user.fitness_goal,
        medical_conditions=conditions,
        age=getattr(user, "age", None),
        activity_level=getattr(user, "activity_level", "lightly_active") or "lightly_active",
        daily_calorie_override=getattr(user, "daily_calorie_override", None),
        water_target_l=getattr(user, "water_target_l", None),
    )
    return UserOut(
        id=user.id,
        email=user.email,
        username=user.username,
        gender=user.gender,
        age=getattr(user, "age", None),
        weight_kg=user.weight_kg,
        height_cm=user.height_cm,
        target_weight_kg=getattr(user, "target_weight_kg", None),
        bmi=_compute_bmi(user.weight_kg, user.height_cm),
        activity_level=getattr(user, "activity_level", "lightly_active") or "lightly_active",
        fitness_goal=user.fitness_goal,
        daily_calorie_override=getattr(user, "daily_calorie_override", None),
        stress_level=getattr(user, "stress_level", "moderate") or "moderate",
        sleep_hours=getattr(user, "sleep_hours", None),
        water_target_l=getattr(user, "water_target_l", None),
        medications=getattr(user, "medications", "") or "",
        preferred_language=getattr(user, "preferred_language", "en") or "en",
        medical_conditions=conditions,
        dietary_preferences=list(user.dietary_preferences_json or []),
        custom_avoid_ingredients=list(user.custom_avoid_json or []),
        custom_health_notes=user.custom_health_notes or "",
        daily_budget=budget,
        created_at=user.created_at,
    )


def _family_to_out(fp: FamilyProfile) -> FamilyProfileOut:
    return FamilyProfileOut(
        id=fp.id,
        name=fp.name,
        relationship_label=fp.relationship_label,
        gender=fp.gender,
        age=getattr(fp, "age", None),
        weight_kg=fp.weight_kg,
        height_cm=fp.height_cm,
        bmi=_compute_bmi(fp.weight_kg, fp.height_cm),
        fitness_goal=fp.fitness_goal,
        medications=getattr(fp, "medications", "") or "",
        medical_conditions=list(fp.medical_conditions_json or []),
        dietary_preferences=list(fp.dietary_preferences_json or []),
        custom_avoid_ingredients=list(fp.custom_avoid_json or []),
        custom_health_notes=fp.custom_health_notes or "",
        created_at=fp.created_at,
    )


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(
    creds: RegisterPayload,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> UserOut:
    """Create a new user account with optional body metrics & rich health profile."""
    settings = get_settings()
    enforce_rate_limit(
        db,
        f"auth:{client_identifier(request)}",
        max_requests=settings.rate_limit_auth_per_15m,
        window_seconds=900,
    )

    if db.scalar(select(User.id).where(User.email == creds.email)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.")
    if creds.username and db.scalar(select(User.id).where(User.username == creds.username)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This username is already taken.")

    user = User(
        email=creds.email,
        username=creds.username,
        password_hash=hash_password(creds.password),
        gender=creds.gender,
        age=creds.age,
        weight_kg=creds.weight_kg,
        height_cm=creds.height_cm,
        target_weight_kg=creds.target_weight_kg,
        activity_level=creds.activity_level,
        fitness_goal=creds.fitness_goal,
        daily_calorie_override=creds.daily_calorie_override,
        stress_level=creds.stress_level,
        sleep_hours=creds.sleep_hours,
        water_target_l=creds.water_target_l,
        medications=creds.medications.strip(),
        preferred_language=creds.preferred_language,
        medical_conditions_json=_clean_str_list(creds.medical_conditions, 40),
        dietary_preferences_json=_clean_str_list(creds.dietary_preferences, 20),
        custom_avoid_json=_clean_str_list(creds.custom_avoid_ingredients, 50),
        custom_health_notes=creds.custom_health_notes.strip(),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email or username is already registered.",
        ) from exc
    db.refresh(user)

    token = create_access_token(user.id, user.email)
    set_auth_cookie(response, token)
    return _user_to_out(user)


@router.post("/login", response_model=UserOut)
def login(
    creds: LoginPayload,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> UserOut:
    """Authenticate by username OR email and set a persistent httpOnly JWT cookie."""
    settings = get_settings()
    enforce_rate_limit(
        db,
        f"auth:{client_identifier(request)}",
        max_requests=settings.rate_limit_auth_per_15m,
        window_seconds=900,
    )

    try:
        key = creds.login_key
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    user = db.scalar(select(User).where(or_(User.email == key, User.username == key)))
    if not user or not verify_password(creds.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password.",
        )

    token = create_access_token(user.id, user.email)
    set_auth_cookie(response, token)
    return _user_to_out(user)


@router.post("/logout")
def logout(response: Response) -> dict[str, str]:
    clear_auth_cookie(response)
    return {"status": "logged_out"}


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)) -> UserOut:
    return _user_to_out(current_user)


@router.patch("/profile", response_model=UserOut)
def update_profile(
    updates: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserOut:
    """Update the authenticated user's profile, optional metrics, medications, language, or conditions."""
    fields = updates.model_fields_set
    if "username" in fields and updates.username != current_user.username:
        if updates.username is not None:
            taken = db.scalar(select(User.id).where(User.username == updates.username))
            if taken and taken != current_user.id:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This username is already taken.")
        current_user.username = updates.username

    direct_fields = (
        "gender", "age", "weight_kg", "height_cm", "target_weight_kg",
        "activity_level", "fitness_goal", "daily_calorie_override",
        "stress_level", "sleep_hours", "water_target_l", "preferred_language",
    )
    for fname in direct_fields:
        if fname in fields:
            setattr(current_user, fname, getattr(updates, fname))

    if "medications" in fields and updates.medications is not None:
        current_user.medications = updates.medications.strip()
    if "medical_conditions" in fields and updates.medical_conditions is not None:
        current_user.medical_conditions_json = _clean_str_list(updates.medical_conditions, 40)
    if "dietary_preferences" in fields and updates.dietary_preferences is not None:
        current_user.dietary_preferences_json = _clean_str_list(updates.dietary_preferences, 20)
    if "custom_avoid_ingredients" in fields and updates.custom_avoid_ingredients is not None:
        current_user.custom_avoid_json = _clean_str_list(updates.custom_avoid_ingredients, 50)
    if "custom_health_notes" in fields and updates.custom_health_notes is not None:
        current_user.custom_health_notes = updates.custom_health_notes.strip()

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username is already taken.") from exc
    db.refresh(current_user)
    return _user_to_out(current_user)


@router.get("/export")
def export_account_data(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Export all user profile, family, scan, and intake log data as JSON (privacy/portability)."""
    family = db.scalars(select(FamilyProfile).where(FamilyProfile.user_id == current_user.id)).all()
    scans = db.scalars(select(Scan).where(Scan.user_id == current_user.id)).all()
    logs = db.scalars(select(IntakeLogEntry).where(IntakeLogEntry.user_id == current_user.id)).all()
    return {
        "profile": _user_to_out(current_user).model_dump(mode="json"),
        "family_profiles": [_family_to_out(fp).model_dump(mode="json") for fp in family],
        "scans": [
            {
                "id": s.id,
                "product_name": s.product_name,
                "barcode": s.barcode,
                "score_grade": s.score_grade,
                "score_numeric": s.score_numeric,
                "serving_size": s.serving_size,
                "nutrition": s.nutrition_json,
                "allergens": s.allergens_json,
                "health_report": s.health_report_json,
                "created_at": s.created_at.isoformat(),
            }
            for s in scans
        ],
        "intake_logs": [
            {
                "day_key": e.day_key,
                "product_name": e.product_name,
                "grams": e.grams,
                "calories_kcal": e.calories_kcal,
                "protein_g": e.protein_g,
                "sugars_g": e.sugars_g,
                "sodium_mg": e.sodium_mg,
            }
            for e in logs
        ],
    }


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Permanently delete the authenticated user and all associated health/scan data."""
    db.delete(current_user)
    db.commit()
    clear_auth_cookie(response)


@router.get("/family-profiles", response_model=list[FamilyProfileOut])
def list_family_profiles(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[FamilyProfileOut]:
    rows = db.scalars(
        select(FamilyProfile)
        .where(FamilyProfile.user_id == current_user.id)
        .order_by(FamilyProfile.created_at.asc())
    ).all()
    return [_family_to_out(fp) for fp in rows]


@router.post("/family-profiles", response_model=FamilyProfileOut, status_code=status.HTTP_201_CREATED)
def create_family_profile(
    body: FamilyProfilePayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FamilyProfileOut:
    existing_count = db.scalar(
        select(func.count(FamilyProfile.id)).where(FamilyProfile.user_id == current_user.id)
    ) or 0
    if existing_count >= 8:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You can save up to 8 family profiles.")

    fp = FamilyProfile(
        user_id=current_user.id,
        name=body.name.strip(),
        relationship_label=body.relationship_label.strip() or "Family",
        gender=body.gender,
        age=body.age,
        weight_kg=body.weight_kg,
        height_cm=body.height_cm,
        fitness_goal=body.fitness_goal,
        medications=body.medications.strip(),
        medical_conditions_json=_clean_str_list(body.medical_conditions, 40),
        dietary_preferences_json=_clean_str_list(body.dietary_preferences, 20),
        custom_avoid_json=_clean_str_list(body.custom_avoid_ingredients, 50),
        custom_health_notes=body.custom_health_notes.strip(),
    )
    db.add(fp)
    db.commit()
    db.refresh(fp)
    return _family_to_out(fp)


@router.delete("/family-profiles/{profile_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_family_profile(
    profile_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    fp = db.scalar(
        select(FamilyProfile).where(
            FamilyProfile.id == profile_id, FamilyProfile.user_id == current_user.id
        )
    )
    if not fp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Family profile not found.")
    db.delete(fp)
    db.commit()
