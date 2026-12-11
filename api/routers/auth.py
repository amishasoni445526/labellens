"""Authentication endpoints: register with health profile, username/email login, profile update."""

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
from api.models import User
from api.rate_limit import client_identifier, enforce_rate_limit
from api.schemas import LoginPayload, RegisterPayload, UserOut, UserProfileUpdate

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _compute_bmi(weight_kg: float | None, height_cm: float | None) -> float | None:
    if not weight_kg or not height_cm or height_cm <= 0:
        return None
    h_m = height_cm / 100.0
    return round(weight_kg / (h_m * h_m), 1)


def _user_to_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        email=user.email,
        username=user.username,
        gender=user.gender,
        weight_kg=user.weight_kg,
        height_cm=user.height_cm,
        bmi=_compute_bmi(user.weight_kg, user.height_cm),
        fitness_goal=user.fitness_goal,
        medical_conditions=list(user.medical_conditions_json or []),
        custom_health_notes=user.custom_health_notes or "",
        created_at=user.created_at,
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
        medical_conditions_json=creds.medical_conditions,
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
    """Update the authenticated user's username, body metrics, fitness goal, or medical conditions."""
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
        current_user.medical_conditions_json = updates.medical_conditions
    if updates.custom_health_notes is not None:
        current_user.custom_health_notes = updates.custom_health_notes.strip()

    db.commit()
    db.refresh(current_user)
    return _user_to_out(current_user)
