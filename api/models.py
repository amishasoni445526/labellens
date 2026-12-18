"""SQLAlchemy ORM models for users, family profiles, scans, intake logs, knowledge & barcode caches."""

from datetime import datetime, timezone
import uuid
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from api.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    username: Mapped[str | None] = mapped_column(String(50), unique=True, index=True, nullable=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    gender: Mapped[str] = mapped_column(String(32), nullable=False, default="prefer_not_to_say")
    age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    height_cm: Mapped[float | None] = mapped_column(Float, nullable=True)
    target_weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    activity_level: Mapped[str] = mapped_column(String(32), nullable=False, default="lightly_active")
    fitness_goal: Mapped[str] = mapped_column(String(60), nullable=False, default="general_wellness")
    daily_calorie_override: Mapped[int | None] = mapped_column(Integer, nullable=True)
    stress_level: Mapped[str] = mapped_column(String(20), nullable=False, default="moderate")
    sleep_hours: Mapped[float | None] = mapped_column(Float, nullable=True)
    water_target_l: Mapped[float | None] = mapped_column(Float, nullable=True)
    medications: Mapped[str] = mapped_column(Text, nullable=False, default="")
    preferred_language: Mapped[str] = mapped_column(String(16), nullable=False, default="en")
    medical_conditions_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    dietary_preferences_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    custom_avoid_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    custom_health_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    scans: Mapped[list["Scan"]] = relationship(
        "Scan", back_populates="user", cascade="all, delete-orphan"
    )
    family_profiles: Mapped[list["FamilyProfile"]] = relationship(
        "FamilyProfile", back_populates="user", cascade="all, delete-orphan"
    )
    intake_logs: Mapped[list["IntakeLogEntry"]] = relationship(
        "IntakeLogEntry", back_populates="user", cascade="all, delete-orphan"
    )


class FamilyProfile(Base):
    __tablename__ = "family_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    relationship_label: Mapped[str] = mapped_column(String(40), nullable=False, default="Family")
    gender: Mapped[str] = mapped_column(String(32), nullable=False, default="prefer_not_to_say")
    age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    height_cm: Mapped[float | None] = mapped_column(Float, nullable=True)
    fitness_goal: Mapped[str] = mapped_column(String(60), nullable=False, default="general_wellness")
    medications: Mapped[str] = mapped_column(Text, nullable=False, default="")
    medical_conditions_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    dietary_preferences_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    custom_avoid_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    custom_health_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="family_profiles")


class Scan(Base):
    __tablename__ = "scans"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    product_name: Mapped[str] = mapped_column(String(200), nullable=False, default="Packaged Food Product")
    product_category: Mapped[str] = mapped_column(String(32), nullable=False, default="general")
    barcode: Mapped[str | None] = mapped_column(String(20), index=True, nullable=True)
    image_url: Mapped[str] = mapped_column(Text, nullable=False, default="")
    raw_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    ocr_confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    serving_size: Mapped[str] = mapped_column(String(100), nullable=False, default="100g")
    nutrition_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    score_numeric: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    score_grade: Mapped[str] = mapped_column(String(4), nullable=False, default="N/A")
    score_breakdown_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    allergens_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    health_report_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    off_meta_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    is_favorite: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    tags_json: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True, nullable=False
    )

    user: Mapped["User"] = relationship("User", back_populates="scans")
    ingredients: Mapped[list["ScanIngredient"]] = relationship(
        "ScanIngredient",
        back_populates="scan",
        cascade="all, delete-orphan",
        order_by="ScanIngredient.position",
    )


class ScanIngredient(Base):
    __tablename__ = "scan_ingredients"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    scan_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("scans.id", ondelete="CASCADE"), index=True, nullable=False
    )
    raw_name: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    scan: Mapped["Scan"] = relationship("Scan", back_populates="ingredients")


class IntakeLogEntry(Base):
    __tablename__ = "intake_logs"
    __table_args__ = (
        Index("ix_intake_logs_user_day", "user_id", "day_key"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    scan_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("scans.id", ondelete="SET NULL"), index=True, nullable=True
    )
    product_name: Mapped[str] = mapped_column(String(200), nullable=False)
    day_key: Mapped[str] = mapped_column(String(10), index=True, nullable=False)  # YYYY-MM-DD
    grams: Mapped[float] = mapped_column(Float, nullable=False, default=100.0)
    calories_kcal: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    protein_g: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    sugars_g: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    sodium_mg: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    sat_fat_g: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    fibre_g: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    logged_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="intake_logs")


class BarcodeCache(Base):
    __tablename__ = "barcode_cache"

    barcode: Mapped[str] = mapped_column(String(20), primary_key=True)
    payload_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class IngredientKnowledge(Base):
    __tablename__ = "ingredient_knowledge"

    normalized_name: Mapped[str] = mapped_column(String(255), primary_key=True)
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False, default="ingredient")
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    health_concerns: Mapped[str] = mapped_column(Text, nullable=False, default="None commonly reported.")
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="seed")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class RateLimitEntry(Base):
    __tablename__ = "rate_limits"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bucket_key: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True, nullable=False
    )
