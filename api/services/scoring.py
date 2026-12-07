"""Deterministic Nutri-Score 2023 (General Foods) scoring engine rescaled to 0-100 & A-E."""

import re
from typing import Any

from api.schemas import NutritionInput


def parse_serving_grams(serving_size: str) -> float | None:
    """Extract numeric gram/ml weight from a serving size string like '30g' or '1 cup (240 ml)'."""
    if not serving_size:
        return None
    # Prefer parenthetical weight like "(30g)" or "(250 ml)"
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
        # Salt (g) = Sodium (mg) * 2.5 / 1000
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


def calculate_nutrition_score(nutrition: NutritionInput, serving_size: str = "100g") -> dict[str, Any]:
    """
    Compute deterministic Nutri-Score 2023 (General Foods) score and rescale to 0-100 & A-E.

    Nutri-Score 2023 negative points N (max 55 + 2 trans-fat extension = 57):
      - Energy: <=335 kJ -> 0, +1 per 335 kJ (max 10)
      - Sugars: <=3.4 g -> 0, +1 per 3.4 g (max 15)
      - Saturated fat: <=1 g -> 0, +1 per 1 g (max 10)
      - Salt: <=0.2 g -> 0, +1 per 0.2 g (max 20)
      - Trans fat extension: +2 penalty if trans_fat_g > 0.5 g / 100g
    Positive points P (max 12 from fibre + protein):
      - Fibre: <=3.0 g -> 0, +1 per 1.1 g (max 5)
      - Protein: <=2.4 g -> 0, +1 per 2.4 g (max 7); excluded when N >= 11
    Net Nutri-Score NS = N - P (range -12 to +57), linearly rescaled to 0-100:
      score_numeric = round((57 - NS) / 69 * 100), clamped to [0, 100]
      Grades: A >= 80, B >= 65, C >= 50, D >= 35, E < 35
    """
    per_100g, notes = normalize_to_100g(nutrition, serving_size)
    missing_fields = [
        k for k in ("energy_kj", "sugars_g", "saturated_fat_g", "salt_g", "fibre_g", "protein_g")
        if per_100g[k] is None
    ]
    if missing_fields:
        notes.append(f"Partial nutrition data; missing: {', '.join(missing_fields)}.")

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

    return {
        "score_numeric": score_numeric,
        "score_grade": grade,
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
