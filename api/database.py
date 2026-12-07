"""Database engine, session factory, and Neon/SQLite compatibility helpers."""

from collections.abc import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from api.config import get_settings


def normalize_database_url(raw_url: str) -> str:
    """Ensure Postgres URLs use the psycopg v3 SQLAlchemy dialect."""
    if raw_url.startswith("postgres://"):
        return raw_url.replace("postgres://", "postgresql+psycopg://", 1)
    if raw_url.startswith("postgresql://") and "+psycopg" not in raw_url:
        return raw_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return raw_url


class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""


settings = get_settings()
db_url = normalize_database_url(settings.database_url)
is_sqlite = db_url.startswith("sqlite")

engine_kwargs: dict = {}
if is_sqlite:
    engine_kwargs["connect_args"] = {"check_same_thread": False}
else:
    # pool_pre_ping recovers gracefully from Neon scale-to-zero idle disconnects.
    engine_kwargs["pool_pre_ping"] = True
    engine_kwargs["pool_recycle"] = 300

engine = create_engine(db_url, **engine_kwargs)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Yield a database session per request and always close it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create tables automatically in local SQLite dev/test environments."""
    import api.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
