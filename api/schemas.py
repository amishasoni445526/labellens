"""Pydantic v2 request and response schemas for validation and serialization."""

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field, field_validator


class AuthCredentials(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if "@" not in cleaned or "." not in cleaned.split("@", 1)[-1]:
            raise ValueError("Please provide a valid email address.")
        return cleaned


class UserOut(BaseModel):
    id: str
    email: str
    created_at: datetime

    model_config = {"from_attributes": True}


class NutritionInput(BaseModel):
    energy_kj: float | None = Field(default=None, ge=0, le=50000)
    energy_kcal: float | None = Field(default=None, ge=0, le=12000)
    sugars_g: float | None = Field(default=None, ge=0, le=1000)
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
    source: str = Field(default="client_ai", pattern="^(client_ai|seed)$")


class ScanCreatePayload(BaseModel):
    product_name: str = Field(default="Packaged Food Product", min_length=1, max_length=200)
    raw_text: str = Field(..., min_length=5, max_length=25000)
    ocr_confidence: float = Field(default=0.0, ge=0.0, le=100.0)
    serving_size: str = Field(default="100g", min_length=1, max_length=100)
    ingredients: list[str] = Field(default_factory=list, max_length=200)
    nutrition: NutritionInput = Field(default_factory=NutritionInput)
    extra_ai_allergens: list[str] = Field(default_factory=list, max_length=25)


class ScanSummaryOut(BaseModel):
    id: str
    product_name: str
    image_url: str
    score_numeric: int
    score_grade: str
    ocr_confidence: float
    allergens: list[AllergenHit]
    created_at: datetime


class ScanDetailOut(BaseModel):
    id: str
    product_name: str
    image_url: str
    raw_text: str
    ocr_confidence: float
    serving_size: str
    nutrition: dict[str, Any]
    score_numeric: int
    score_grade: str
    score_breakdown: dict[str, Any]
    allergens: list[AllergenHit]
    ingredients: list[IngredientExplanationOut]
    unknown_ingredients: list[str]
    disclaimer: str
    created_at: datetime


class CompareResponseOut(BaseModel):
    scans: list[ScanDetailOut]
