"""Authentication endpoints: register, login, profile preferences, and family profiles."""

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import or_, select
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
from api.models import FamilyProfile, User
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


def _clean_str_list(items: list[str] | None, limit: int = 40) -> list[str]:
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
    )
    return UserOut(
        id=user.id,
        email=user.email,
        username=user.username,
        gender=user.gender,
        weight_kg=user.weight_kg,
        height_cm=user.height_cm,
        bmi=_compute_bmi(user.weight_kg, user.height_cm),
        fitness_goal=user.fitness_goal,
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
        weight_kg=fp.weight_kg,
        height_cm=fp.height_cm,
        bmi=_compute_bmi(fp.weight_kg, fp.height_cm),
        fitness_goal=fp.fitness_goal,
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
    """Create a new user account with username + health profile and issue a persistent cookie."""
    settings = get_settings()
    enforce_rate_limit(
        db,
        f"auth:{client_identifier(request)}",
        max_requests=settings.rate_limit_auth_per_15m,
        window_seconds=900,
    )

    if db.scalar(select(User).where(User.email == creds.email)):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    if creds.username and db.scalar(select(User).where(User.username == creds.username)):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This username is already taken.",
        )

    user = User(
        email=creds.email,
        username=creds.username,
        password_hash=hash_password(creds.password),
        gender=creds.gender,
        weight_kg=creds.weight_kg,
        height_cm=creds.height_cm,
        fitness_goal=creds.fitness_goal,
        medical_conditions_json=_clean_str_list(creds.medical_conditions, 20),
        dietary_preferences_json=_clean_str_list(creds.dietary_preferences, 15),
        custom_avoid_json=_clean_str_list(creds.custom_avoid_ingredients, 40),
        custom_health_notes=creds.custom_health_notes.strip(),
    )
    db.add(user)
    db.commit()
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

    user = db.scalar(
        select(User).where(or_(User.email == key, User.username == key))
    )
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
    """Clear the authentication cookie."""
    clear_auth_cookie(response)
    return {"status": "logged_out"}


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)) -> UserOut:
    """Return the currently logged-in user and health profile."""
    return _user_to_out(current_user)


@router.patch("/profile", response_model=UserOut)
def update_profile(
    updates: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserOut:
    """Update the authenticated user's profile, dietary preferences, or custom avoid list."""
    if updates.username is not None and updates.username != current_user.username:
        taken = db.scalar(select(User).where(User.username == updates.username))
        if taken and taken.id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This username is already taken.",
            )
        current_user.username = updates.username

    if updates.gender is not None:
        current_user.gender = updates.gender
    if updates.weight_kg is not None:
        current_user.weight_kg = updates.weight_kg
    if updates.height_cm is not None:
        current_user.height_cm = updates.height_cm
    if updates.fitness_goal is not None:
        current_user.fitness_goal = updates.fitness_goal
    if updates.medical_conditions is not None:
        current_user.medical_conditions_json = _clean_str_list(updates.medical_conditions, 20)
    if updates.dietary_preferences is not None:
        current_user.dietary_preferences_json = _clean_str_list(updates.dietary_preferences, 15)
    if updates.custom_avoid_ingredients is not None:
        current_user.custom_avoid_json = _clean_str_list(updates.custom_avoid_ingredients, 40)
    if updates.custom_health_notes is not None:
        current_user.custom_health_notes = updates.custom_health_notes.strip()

    db.commit()
    db.refresh(current_user)
    return _user_to_out(current_user)


@router.get("/family-profiles", response_model=list[FamilyProfileOut])
def list_family_profiles(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[FamilyProfileOut]:
    """List additional family profiles belonging to the user."""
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
    """Create a family member profile so scans evaluate verdicts for everyone in the household."""
    existing_count = len(
        db.scalars(select(FamilyProfile.id).where(FamilyProfile.user_id == current_user.id)).all()
    )
    if existing_count >= 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You can save up to 8 family profiles.",
        )

    fp = FamilyProfile(
        user_id=current_user.id,
        name=body.name.strip(),
        relationship_label=body.relationship_label.strip() or "Family",
        gender=body.gender,
        weight_kg=body.weight_kg,
        height_cm=body.height_cm,
        fitness_goal=body.fitness_goal,
        medical_conditions_json=_clean_str_list(body.medical_conditions, 20),
        dietary_preferences_json=_clean_str_list(body.dietary_preferences, 15),
        custom_avoid_json=_clean_str_list(body.custom_avoid_ingredients, 40),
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
