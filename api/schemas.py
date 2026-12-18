"""Pydantic v2 request and response schemas for validation and serialization."""

from datetime import datetime
import re
from typing import Any
from pydantic import BaseModel, Field, field_validator


USERNAME_RE = re.compile(r"^[a-zA-Z0-9_]{3,30}$")


class RegisterPayload(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    username: str | None = Field(default=None, min_length=3, max_length=30)
    password: str = Field(..., min_length=8, max_length=128)
    gender: str = Field(default="prefer_not_to_say", max_length=32)
    age: int | None = Field(default=None, ge=1, le=120)
    weight_kg: float | None = Field(default=None, ge=10, le=350)
    height_cm: float | None = Field(default=None, ge=50, le=260)
    target_weight_kg: float | None = Field(default=None, ge=10, le=350)
    activity_level: str = Field(default="lightly_active", max_length=32)
    fitness_goal: str = Field(default="general_wellness", max_length=60)
    daily_calorie_override: int | None = Field(default=None, ge=800, le=8000)
    stress_level: str = Field(default="moderate", max_length=20)
    sleep_hours: float | None = Field(default=None, ge=1, le=16)
    water_target_l: float | None = Field(default=None, ge=0.5, le=10)
    medications: str = Field(default="", max_length=400)
    preferred_language: str = Field(default="en", pattern="^(en|hinglish|hi)$")
    medical_conditions: list[str] = Field(default_factory=list, max_length=40)
    dietary_preferences: list[str] = Field(default_factory=list, max_length=20)
    custom_avoid_ingredients: list[str] = Field(default_factory=list, max_length=50)
    custom_health_notes: str = Field(default="", max_length=500)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if "@" not in cleaned or "." not in cleaned.split("@", 1)[-1]:
            raise ValueError("Please provide a valid email address.")
        return cleaned

    @field_validator("username")
    @classmethod
    def normalize_username(cls, v: str | None) -> str | None:
        if v is None or not v.strip():
            return None
        cleaned = v.strip().lower()
        if not USERNAME_RE.match(cleaned):
            raise ValueError("Username must be 3-30 characters (letters, numbers, underscores).")
        return cleaned


class LoginPayload(BaseModel):
    identifier: str | None = Field(default=None, min_length=3, max_length=255)
    email: str | None = Field(default=None, min_length=3, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)

    @property
    def login_key(self) -> str:
        raw = (self.identifier or self.email or "").strip().lower()
        if not raw:
            raise ValueError("Username or email is required.")
        return raw


class UserProfileUpdate(BaseModel):
    username: str | None = Field(default=None, min_length=3, max_length=30)
    gender: str | None = Field(default=None, max_length=32)
    age: int | None = Field(default=None, ge=1, le=120)
    weight_kg: float | None = Field(default=None, ge=10, le=350)
    height_cm: float | None = Field(default=None, ge=50, le=260)
    target_weight_kg: float | None = Field(default=None, ge=10, le=350)
    activity_level: str | None = Field(default=None, max_length=32)
    fitness_goal: str | None = Field(default=None, max_length=60)
    daily_calorie_override: int | None = Field(default=None, ge=800, le=8000)
    stress_level: str | None = Field(default=None, max_length=20)
    sleep_hours: float | None = Field(default=None, ge=1, le=16)
    water_target_l: float | None = Field(default=None, ge=0.5, le=10)
    medications: str | None = Field(default=None, max_length=400)
    preferred_language: str | None = Field(default=None, pattern="^(en|hinglish|hi)$")
    medical_conditions: list[str] | None = Field(default=None, max_length=40)
    dietary_preferences: list[str] | None = Field(default=None, max_length=20)
    custom_avoid_ingredients: list[str] | None = Field(default=None, max_length=50)
    custom_health_notes: str | None = Field(default=None, max_length=500)

    @field_validator("username")
    @classmethod
    def normalize_username(cls, v: str | None) -> str | None:
        if v is None or not v.strip():
            return None
        cleaned = v.strip().lower()
        if not USERNAME_RE.match(cleaned):
            raise ValueError("Username must be 3-30 characters (letters, numbers, underscores).")
        return cleaned


class UserOut(BaseModel):
    id: str
    email: str
    username: str | None = None
    gender: str = "prefer_not_to_say"
    age: int | None = None
    weight_kg: float | None = None
    height_cm: float | None = None
    target_weight_kg: float | None = None
    bmi: float | None = None
    activity_level: str = "lightly_active"
    fitness_goal: str = "general_wellness"
    daily_calorie_override: int | None = None
    stress_level: str = "moderate"
    sleep_hours: float | None = None
    water_target_l: float | None = None
    medications: str = ""
    preferred_language: str = "en"
    medical_conditions: list[str] = Field(default_factory=list)
    dietary_preferences: list[str] = Field(default_factory=list)
    custom_avoid_ingredients: list[str] = Field(default_factory=list)
    custom_health_notes: str = ""
    daily_budget: dict[str, float] = Field(default_factory=dict)
    created_at: datetime


class FamilyProfilePayload(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    relationship_label: str = Field(default="Family", max_length=40)
    gender: str = Field(default="prefer_not_to_say", max_length=32)
    age: int | None = Field(default=None, ge=1, le=120)
    weight_kg: float | None = Field(default=None, ge=5, le=350)
    height_cm: float | None = Field(default=None, ge=40, le=260)
    fitness_goal: str = Field(default="general_wellness", max_length=60)
    medications: str = Field(default="", max_length=400)
    medical_conditions: list[str] = Field(default_factory=list, max_length=40)
    dietary_preferences: list[str] = Field(default_factory=list, max_length=20)
    custom_avoid_ingredients: list[str] = Field(default_factory=list, max_length=50)
    custom_health_notes: str = Field(default="", max_length=500)


class FamilyProfileOut(FamilyProfilePayload):
    id: str
    bmi: float | None = None
    created_at: datetime


class RecommendedSwapOut(BaseModel):
    name: str
    reason: str
    search_query: str
    links: dict[str, str] = Field(default_factory=dict)


class ClaimCheckOut(BaseModel):
    claim: str
    status: str  # verified | caution | misleading
    summary: str


class CustomHealthReportOut(BaseModel):
    verdict: str = "Limit"  # Safe | Limit | Avoid
    headline: str = ""
    safe_serving_advice: str = ""
    safe_serving_grams: int | None = None
    portion_equivalent: str = ""
    can_compensate: bool = True
    compensation_tips: list[str] = Field(default_factory=list)
    recommended_swaps: list[RecommendedSwapOut] = Field(default_factory=list)
    is_personalized: bool = True
    bmi: float | None = None
    condition_impacts: list[str] = Field(default_factory=list)
    gym_fitness_fit: str = ""
    better_alternative_tip: str = ""
    source: str = "deterministic"


class FamilyVerdictOut(BaseModel):
    profile_id: str
    name: str
    relationship_label: str
    verdict: str
    headline: str
    safe_serving_grams: int | None = None
    top_reason: str = ""


class NutritionInput(BaseModel):
    energy_kj: float | None = Field(default=None, ge=0, le=50000)
    energy_kcal: float | None = Field(default=None, ge=0, le=12000)
    sugars_g: float | None = Field(default=None, ge=0, le=1000)
    added_sugars_g: float | None = Field(default=None, ge=0, le=1000)
    saturated_fat_g: float | None = Field(default=None, ge=0, le=1000)
    trans_fat_g: float | None = Field(default=None, ge=0, le=1000)
    sodium_mg: float | None = Field(default=None, ge=0, le=500000)
    salt_g: float | None = Field(default=None, ge=0, le=1000)
    fibre_g: float | None = Field(default=None, ge=0, le=1000)
    protein_g: float | None = Field(default=None, ge=0, le=1000)
    basis: str = Field(default="per_100g", pattern="^(per_100g|per_serving)$")


class AllergenHit(BaseModel):
    allergen: str
    matched_terms: list[str]
    source: str = "deterministic"
    severity: str = "contains"  # contains | may_contain


class IngredientExplanationOut(BaseModel):
    raw_name: str
    normalized_name: str
    display_name: str
    category: str
    explanation: str
    health_concerns: str
    source: str
    known: bool = True


class IngredientKnowledgeUpsert(BaseModel):
    raw_name: str = Field(..., min_length=1, max_length=255)
    display_name: str = Field(..., min_length=1, max_length=255)
    category: str = Field(default="ingredient", min_length=1, max_length=80)
    explanation: str = Field(..., min_length=3, max_length=2000)
    health_concerns: str = Field(default="None commonly reported.", max_length=1000)
    source: str = Field(default="client_ai", pattern="^(client_ai|groq_ai|seed)$")


class ScanCreatePayload(BaseModel):
    product_name: str = Field(default="Packaged Food Product", min_length=1, max_length=200)
    product_category: str = Field(default="general", pattern="^(general|beverage|oil_or_cheese)$")
    barcode: str | None = Field(default=None, max_length=20)
    raw_text: str = Field(..., min_length=5, max_length=25000)
    ocr_confidence: float = Field(default=0.0, ge=0.0, le=100.0)
    serving_size: str = Field(default="100g", min_length=1, max_length=100)
    ingredients: list[str] = Field(default_factory=list, max_length=200)
    nutrition: NutritionInput = Field(default_factory=NutritionInput)
    extra_ai_allergens: list[str] = Field(default_factory=list, max_length=25)
    product_image_url: str = Field(default="", max_length=1000)
    off_meta: dict[str, Any] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list, max_length=15)
    use_personalized_health: bool = True


class ScanUpdatePayload(BaseModel):
    product_name: str | None = Field(default=None, min_length=1, max_length=200)
    product_category: str | None = Field(default=None, pattern="^(general|beverage|oil_or_cheese)$")
    serving_size: str | None = Field(default=None, min_length=1, max_length=100)
    ingredients: list[str] | None = Field(default=None, max_length=200)
    nutrition: NutritionInput | None = None
    is_favorite: bool | None = None
    tags: list[str] | None = Field(default=None, max_length=15)
    use_personalized_health: bool | None = None
    reanalyze_health: bool = False


class ScanAskPayload(BaseModel):
    question: str = Field(..., min_length=2, max_length=500)


class ScanClaimCheckPayload(BaseModel):
    claims: list[str] = Field(..., min_length=1, max_length=10)


class ScanSummaryOut(BaseModel):
    id: str
    product_name: str
    product_category: str = "general"
    barcode: str | None = None
    image_url: str
    score_numeric: int | None = None
    score_grade: str
    verdict: str | None = None
    ocr_confidence: float
    allergens: list[AllergenHit]
    is_favorite: bool = False
    tags: list[str] = Field(default_factory=list)
    nova_group: int | None = None
    created_at: datetime


class ScanDetailOut(BaseModel):
    id: str
    product_name: str
    product_category: str = "general"
    barcode: str | None = None
    image_url: str
    raw_text: str
    ocr_confidence: float
    serving_size: str
    nutrition: dict[str, Any]
    score_numeric: int | None = None
    score_grade: str
    score_breakdown: dict[str, Any]
    allergens: list[AllergenHit]
    ingredients: list[IngredientExplanationOut]
    unknown_ingredients: list[str]
    health_report: CustomHealthReportOut | None = None
    off_meta: dict[str, Any] = Field(default_factory=dict)
    dietary_analysis: dict[str, Any] = Field(default_factory=dict)
    family_verdicts: list[FamilyVerdictOut] = Field(default_factory=list)
    daily_budget: dict[str, float] = Field(default_factory=dict)
    is_favorite: bool = False
    tags: list[str] = Field(default_factory=list)
    disclaimer: str
    created_at: datetime


class CompareResponseOut(BaseModel):
    scans: list[ScanDetailOut]


class IntakeLogCreatePayload(BaseModel):
    scan_id: str | None = None
    product_name: str = Field(..., min_length=1, max_length=200)
    day_key: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    grams: float = Field(..., gt=0, le=5000)
    calories_kcal: float | None = Field(default=None, ge=0, le=20000)
    protein_g: float | None = Field(default=None, ge=0, le=1000)
    sugars_g: float | None = Field(default=None, ge=0, le=1000)
    sodium_mg: float | None = Field(default=None, ge=0, le=100000)
    sat_fat_g: float | None = Field(default=None, ge=0, le=1000)
    fibre_g: float | None = Field(default=None, ge=0, le=1000)


class IntakeLogOut(BaseModel):
    id: str
    scan_id: str | None = None
    product_name: str
    day_key: str
    grams: float
    calories_kcal: float
    protein_g: float
    sugars_g: float
    sodium_mg: float
    sat_fat_g: float
    fibre_g: float
    logged_at: datetime


class DailyLogResponseOut(BaseModel):
    day_key: str
    entries: list[IntakeLogOut]
    totals: dict[str, float]
    budget: dict[str, float]


class WeeklyDigestOut(BaseModel):
    days: list[dict[str, Any]]
    averages: dict[str, float]
    scan_verdicts: dict[str, int]
    total_scans_7d: int
    avg_score_7d: float | None = None
    budget: dict[str, float]
