"""Deterministic Nutri-Score 2023 scoring engine (general foods + beverages) & daily budget."""

import re
from typing import Any

from api.schemas import NutritionInput

CORE_NUTRIENT_KEYS = ("energy_kj", "sugars_g", "saturated_fat_g", "salt_g", "fibre_g", "protein_g")


def parse_serving_grams(serving_size: str) -> float | None:
    """Extract numeric gram/ml weight from a serving size string like '30g' or '1 cup (240 ml)'."""
    if not serving_size:
        return None
    paren_match = re.search(r"\((\d+(?:\.\d+)?)\s*(g|gm|grams|ml)\b", serving_size, re.IGNORECASE)
    if paren_match:
        val = float(paren_match.group(1))
        return val if val > 0 else None

    match = re.search(r"(\d+(?:\.\d+)?)\s*(g|gm|grams|ml)\b", serving_size, re.IGNORECASE)
    if match:
        val = float(match.group(1))
        return val if val > 0 else None
    return None


def _threshold_points(value: float, step: float, max_pts: int, start: float = 0.0) -> int:
    """Compute stepped points where values <= start+step score 0, up to max_pts."""
    if value <= start + step:
        return 0
    for pts in range(1, max_pts):
        if value <= start + step * (pts + 1):
            return pts
    return max_pts


def _cutoff_points(value: float, cutoffs: list[float]) -> int:
    """Return number of cutoffs strictly exceeded by value."""
    pts = 0
    for c in cutoffs:
        if value > c:
            pts += 1
        else:
            break
    return pts


def _salt_points(salt_g: float) -> int:
    """Nutri-Score 2023 salt scale: 0.2g step up to 20 points (>4.0g -> 20)."""
    return _threshold_points(salt_g, step=0.2, max_pts=20, start=0.0)


def _fibre_points(fibre_g: float) -> int:
    """Nutri-Score 2023 fibre scale: <=3g -> 0, then 1.1g steps up to 5 pts (>7.4g)."""
    if fibre_g <= 3.0:
        return 0
    for pts in range(1, 5):
        if fibre_g <= 3.0 + 1.1 * pts:
            return pts
    return 5


def normalize_to_100g(nutrition: NutritionInput, serving_size: str) -> tuple[dict[str, float | None], list[str]]:
    """Normalize nutrition fields to per-100g/ml values and record any caveats."""
    notes: list[str] = []
    factor = 1.0
    if nutrition.basis == "per_serving":
        grams = parse_serving_grams(serving_size)
        if grams and grams > 0:
            factor = 100.0 / grams
        else:
            notes.append("Serving weight missing; treated per-serving values as per 100g.")

    def scale(v: float | None) -> float | None:
        return round(v * factor, 3) if v is not None else None

    energy_kj = scale(nutrition.energy_kj)
    if energy_kj is None and nutrition.energy_kcal is not None:
        energy_kj = round(nutrition.energy_kcal * factor * 4.184, 3)

    salt_g = scale(nutrition.salt_g)
    if salt_g is None and nutrition.sodium_mg is not None:
        salt_g = round((nutrition.sodium_mg * factor * 2.5) / 1000.0, 3)

    per_100g = {
        "energy_kj": energy_kj,
        "sugars_g": scale(nutrition.sugars_g),
        "saturated_fat_g": scale(nutrition.saturated_fat_g),
        "trans_fat_g": scale(nutrition.trans_fat_g),
        "salt_g": salt_g,
        "fibre_g": scale(nutrition.fibre_g),
        "protein_g": scale(nutrition.protein_g),
    }
    return per_100g, notes


def calculate_nutrition_score(
    nutrition: NutritionInput,
    serving_size: str = "100g",
    product_category: str = "general",
) -> dict[str, Any]:
    """
    Compute deterministic Nutri-Score 2023 score and rescale to 0-100 & A-E.

    Supports:
      - ``general`` (default): General solid foods (Nutri-Score 2023)
      - ``beverage``: Stricter liquid sugar & energy thresholds (Nutri-Score 2023 beverages)
      - ``oil_or_cheese``: Uses general scale with a category note

    If NO core nutrition values are provided at all, returns ``is_complete=False``,
    ``score_numeric=None``, ``score_grade="N/A"`` so ingredients-only labels never
    falsely receive Grade A (83/100).
    """
    per_100g, notes = normalize_to_100g(nutrition, serving_size)
    category = (product_category or "general").lower()
    if category not in ("general", "beverage", "oil_or_cheese"):
        category = "general"

    present_fields = [k for k in CORE_NUTRIENT_KEYS if per_100g[k] is not None]
    missing_fields = [k for k in CORE_NUTRIENT_KEYS if per_100g[k] is None]
    completeness_ratio = round(len(present_fields) / len(CORE_NUTRIENT_KEYS), 2)

    if len(present_fields) == 0:
        notes.append(
            "No nutrition values provided; score cannot be calculated yet. "
            "Scan or enter the nutrition table for a Nutri-Score."
        )
        return {
            "score_numeric": None,
            "score_grade": "N/A",
            "product_category": category,
            "is_complete": False,
            "is_partial": True,
            "completeness_ratio": 0.0,
            "per_100g": per_100g,
            "negative_points": {
                "total": 0,
                "energy": 0,
                "sugars": 0,
                "saturated_fat": 0,
                "salt": 0,
                "trans_fat_penalty": 0,
            },
            "positive_points": {
                "total": 0,
                "fibre": 0,
                "protein": 0,
                "protein_capped_by_nutriscore_rule": False,
            },
            "net_nutriscore": None,
            "notes": notes,
        }

    if missing_fields:
        notes.append(f"Partial nutrition data; missing: {', '.join(missing_fields)}.")

    if category == "beverage":
        energy_pts = _cutoff_points(
            per_100g["energy_kj"] or 0.0,
            [30, 90, 150, 210, 240, 270, 300, 330, 360, 390],
        )
        sugar_pts = _cutoff_points(
            per_100g["sugars_g"] or 0.0,
            [0.5, 2.0, 3.5, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0],
        )
        sat_fat_pts = _threshold_points(per_100g["saturated_fat_g"] or 0.0, step=1.0, max_pts=10)
        salt_pts = _salt_points(per_100g["salt_g"] or 0.0)
        trans_fat_penalty = 2 if (per_100g["trans_fat_g"] or 0.0) > 0.5 else 0
        negative_points = energy_pts + sugar_pts + sat_fat_pts + salt_pts + trans_fat_penalty

        fibre_pts = _fibre_points(per_100g["fibre_g"] or 0.0)
        protein_pts = _cutoff_points(
            per_100g["protein_g"] or 0.0,
            [1.2, 1.5, 1.8, 2.1, 2.4, 2.7, 3.0],
        )
        protein_capped = False
        positive_points = fibre_pts + protein_pts
        net_nutriscore = negative_points - positive_points
        rescaled = round(((52 - net_nutriscore) / 64.0) * 100.0)
        score_numeric = max(0, min(100, rescaled))

        if (per_100g["energy_kj"] or 0.0) <= 5 and (per_100g["sugars_g"] or 0.0) <= 0.1 and (per_100g["salt_g"] or 0.0) <= 0.05:
            grade = "A"
            score_numeric = max(score_numeric, 95)
        elif net_nutriscore <= 2:
            grade = "B"
        elif net_nutriscore <= 6:
            grade = "C"
        elif net_nutriscore <= 9:
            grade = "D"
        else:
            grade = "E"
        notes.append("Scored with Nutri-Score 2023 beverage thresholds.")
    else:
        energy_pts = _threshold_points(per_100g["energy_kj"] or 0.0, step=335.0, max_pts=10)
        sugar_pts = _threshold_points(per_100g["sugars_g"] or 0.0, step=3.4, max_pts=15)
        sat_fat_pts = _threshold_points(per_100g["saturated_fat_g"] or 0.0, step=1.0, max_pts=10)
        salt_pts = _salt_points(per_100g["salt_g"] or 0.0)
        trans_fat_penalty = 2 if (per_100g["trans_fat_g"] or 0.0) > 0.5 else 0

        negative_points = energy_pts + sugar_pts + sat_fat_pts + salt_pts + trans_fat_penalty

        fibre_pts = _fibre_points(per_100g["fibre_g"] or 0.0)
        raw_protein_pts = _threshold_points(per_100g["protein_g"] or 0.0, step=2.4, max_pts=7)

        protein_capped = negative_points >= 11
        protein_pts = 0 if protein_capped else raw_protein_pts
        positive_points = fibre_pts + protein_pts

        net_nutriscore = negative_points - positive_points  # [-12, +57]
        rescaled = round(((57 - net_nutriscore) / 69.0) * 100.0)
        score_numeric = max(0, min(100, rescaled))

        if score_numeric >= 80:
            grade = "A"
        elif score_numeric >= 65:
            grade = "B"
        elif score_numeric >= 50:
            grade = "C"
        elif score_numeric >= 35:
            grade = "D"
        else:
            grade = "E"

        if category == "oil_or_cheese":
            notes.append("Category tagged as fats/oils/cheese; evaluate portions carefully.")

    return {
        "score_numeric": score_numeric,
        "score_grade": grade,
        "product_category": category,
        "is_complete": len(missing_fields) == 0,
        "is_partial": len(missing_fields) > 0,
        "completeness_ratio": completeness_ratio,
        "per_100g": per_100g,
        "negative_points": {
            "total": negative_points,
            "energy": energy_pts,
            "sugars": sugar_pts,
            "saturated_fat": sat_fat_pts,
            "salt": salt_pts,
            "trans_fat_penalty": trans_fat_penalty,
        },
        "positive_points": {
            "total": positive_points,
            "fibre": fibre_pts,
            "protein": protein_pts,
            "protein_capped_by_nutriscore_rule": protein_capped,
        },
        "net_nutriscore": net_nutriscore,
        "notes": notes,
    }


ACTIVITY_MULTIPLIERS: dict[str, float] = {
    "sedentary": 1.2,
    "lightly_active": 1.375,
    "moderately_active": 1.55,
    "very_active": 1.725,
    "athlete": 1.9,
}


def compute_daily_budget(
    weight_kg: float | None = None,
    height_cm: float | None = None,
    gender: str = "prefer_not_to_say",
    fitness_goal: str = "general_wellness",
    medical_conditions: list[str] | None = None,
    age: int | None = None,
    activity_level: str = "lightly_active",
    daily_calorie_override: int | None = None,
    water_target_l: float | None = None,
) -> dict[str, float]:
    """Compute daily reference targets using real Mifflin-St Jeor (when age/height/weight given),
    activity level, fitness goal, and medical conditions."""
    conds = [c.lower() for c in (medical_conditions or [])]
    goal = (fitness_goal or "general_wellness").lower()
    act_mult = ACTIVITY_MULTIPLIERS.get((activity_level or "lightly_active").lower(), 1.375)
    effective_age = age if (age and 1 <= age <= 120) else 30

    if daily_calorie_override and 800 <= daily_calorie_override <= 8000:
        tdee = float(daily_calorie_override)
        calories = tdee
    elif weight_kg and height_cm:
        sex_offset = 5 if gender == "male" else (-161 if gender == "female" else -78)
        bmr = 10 * weight_kg + 6.25 * height_cm - 5 * effective_age + sex_offset
        tdee = bmr * act_mult
        if "fat_loss" in goal or "loss" in goal:
            calories = max(1250.0, tdee - 350.0)
        elif "muscle" in goal or "gym" in goal:
            calories = tdee + 250.0
        elif "endurance" in goal:
            calories = tdee + 200.0
        else:
            calories = tdee
    else:
        tdee = 2000.0 if gender != "male" else 2300.0
        calories = tdee
        if "fat_loss" in goal or "loss" in goal:
            calories = max(1350.0, tdee - 300.0)
        elif "muscle" in goal or "gym" in goal:
            calories = tdee + 200.0

    is_child = any("child" in c or "toddler" in c for c in conds) or (age is not None and age < 13)
    is_pregnancy = any("pregnan" in c or "breastfeed" in c for c in conds)

    if is_child:
        calories = min(calories, 1600.0)
        protein_g = (weight_kg or 25.0) * 1.1
    elif "fat_loss" in goal or "loss" in goal:
        protein_g = (weight_kg or 68.0) * 1.6
    elif "muscle" in goal or "gym" in goal:
        protein_g = (weight_kg or 72.0) * 1.8
    elif "endurance" in goal:
        protein_g = (weight_kg or 70.0) * 1.4
    elif is_pregnancy:
        calories = calories + 250.0 if not daily_calorie_override else calories
        protein_g = max(70.0, (weight_kg or 62.0) * 1.2)
    else:
        protein_g = (weight_kg or 68.0) * 1.0

    # Kidney CKD lowers protein ceiling unless supervised
    if any("kidney care" in c or "ckd" in c for c in conds):
        protein_g = min(protein_g, (weight_kg or 68.0) * 0.85)

    sugars_g = 35.0
    if is_child:
        sugars_g = 20.0
    elif any("diabet" in c or "pcod" in c or "pcos" in c or "insulin" in c or "triglycerid" in c or "metabolic" in c for c in conds):
        sugars_g = 25.0

    sodium_mg = 2300.0
    if is_child:
        sodium_mg = 1500.0
    elif any("hypertension" in c or "high bp" in c or "kidney" in c or "heart disease" in c for c in conds):
        sodium_mg = 1500.0

    sat_fat_g = 20.0
    if any("cholesterol" in c or "heart" in c or "fatty liver" in c or "gallbladder" in c or "triglycerid" in c for c in conds):
        sat_fat_g = 15.0

    fibre_g = 18.0 if is_child else 28.0
    if any("constipat" in c or "cholesterol" in c or "diabet" in c for c in conds) and not is_child:
        fibre_g = 32.0

    return {
        "calories_kcal": round(calories),
        "protein_g": round(max(25.0 if is_child else 45.0, protein_g), 1),
        "sugars_g": round(sugars_g, 1),
        "sodium_mg": round(sodium_mg),
        "sat_fat_g": round(sat_fat_g, 1),
        "fibre_g": round(fibre_g, 1),
        "water_l": round(water_target_l or (1.5 if is_child else (weight_kg * 0.033 if weight_kg else 2.5)), 1),
    }
