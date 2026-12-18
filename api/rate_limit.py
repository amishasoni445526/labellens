"""Postgres-backed sliding-window rate limiter for serverless endpoints."""

from datetime import datetime, timedelta, timezone
from fastapi import HTTPException, Request, status
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from api.models import RateLimitEntry


def client_identifier(request: Request, user_id: str | None = None) -> str:
    """Derive a stable rate-limit key from user ID or client IP."""
    if user_id:
        return f"user:{user_id}"
    forwarded = request.headers.get("x-forwarded-for")
    ip = forwarded.split(",")[0].strip() if forwarded else (request.client.host if request.client else "unknown")
    return f"ip:{ip}"


def enforce_rate_limit(
    db: Session,
    bucket_key: str,
    max_requests: int,
    window_seconds: int,
) -> None:
    """Record a request hit and raise HTTP 429 if the sliding window quota is exceeded."""
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(seconds=window_seconds)
    stale_cutoff = now - timedelta(days=1)

    db.execute(
        delete(RateLimitEntry).where(
            (
                (RateLimitEntry.bucket_key == bucket_key)
                & (RateLimitEntry.created_at < cutoff)
            )
            | (RateLimitEntry.created_at < stale_cutoff)
        )
    )

    recent_count = db.scalar(
        select(func.count(RateLimitEntry.id)).where(
            RateLimitEntry.bucket_key == bucket_key,
            RateLimitEntry.created_at >= cutoff,
        )
    ) or 0

    if recent_count >= max_requests:
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please wait a bit before trying again.",
        )

    db.add(RateLimitEntry(bucket_key=bucket_key, created_at=now))
    db.commit()
