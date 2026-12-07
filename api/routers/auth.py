"""Authentication endpoints: register, login, logout, and current user."""

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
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
from api.schemas import AuthCredentials, UserOut

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(
    creds: AuthCredentials,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> User:
    """Create a new user account and issue an httpOnly JWT cookie."""
    settings = get_settings()
    enforce_rate_limit(
        db,
        f"auth:{client_identifier(request)}",
        max_requests=settings.rate_limit_auth_per_15m,
        window_seconds=900,
    )

    existing = db.scalar(select(User).where(User.email == creds.email))
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(email=creds.email, password_hash=hash_password(creds.password))
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.email)
    set_auth_cookie(response, token)
    return user


@router.post("/login", response_model=UserOut)
def login(
    creds: AuthCredentials,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> User:
    """Authenticate an existing user and set an httpOnly JWT cookie."""
    settings = get_settings()
    enforce_rate_limit(
        db,
        f"auth:{client_identifier(request)}",
        max_requests=settings.rate_limit_auth_per_15m,
        window_seconds=900,
    )

    user = db.scalar(select(User).where(User.email == creds.email))
    if not user or not verify_password(creds.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token = create_access_token(user.id, user.email)
    set_auth_cookie(response, token)
    return user


@router.post("/logout")
def logout(response: Response) -> dict[str, str]:
    """Clear the authentication cookie."""
    clear_auth_cookie(response)
    return {"status": "logged_out"}


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)) -> User:
    """Return the currently logged-in user."""
    return current_user
