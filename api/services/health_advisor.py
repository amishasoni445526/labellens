"""Hybrid personalized health & fitness advisor (deterministic clinical rules + Gemini 3.5 Flash Lite)."""

import json
import logging
from typing import Any
from pydantic import BaseModel, Field

from api.config import get_settings
from api.models import User
from api.schemas import AllergenHit, CustomHealthReportOut

logger = logging.getLogger(__name__)


class _GeminiHealthSchema(BaseModel):
    verdict: str = Field(description="One of: Safe, Limit, Avoid")
    headline: str = Field(description="Short 1-sentence personalized verdict headline.")
    safe_serving_advice: str = Field(description="Practical guidance on how much is safe to eat per day.")
    condition_impacts: list[str] = Field(description="2-4 bullet points explaining impact on user's medical conditions.")
    gym_fitness_fit: str = Field(description="How this fits the user's gym/fitness goal and body profile.")
    better_alternative_tip: str = Field(description="One actionable swap or pairing tip.")


def _compute_bmi(weight_kg: float | None, height_cm: float | None) -> float | None:
    if not weight_kg or not height_cm or height_cm <= 0:
        return None
    h_m = height_cm / 100.0
    return round(weight_kg / (h_m * h_m), 1)


def _find_matching_terms(ing_text: str, terms: tuple[str, ...]) -> list[str]:
    return [t for t in terms if t in ing_text]


def _deterministic_health_report(
    user: User,
    product_name: str,
    ingredients: list[str],
    score_result: dict[str, Any],
    allergens: list[AllergenHit],
) -> CustomHealthReportOut:
    """Compute a deterministic, condition- and ingredient-aware report with safe-serving limits."""
    per_100g = score_result.get("per_100g") or {}
    has_nutrition = any(
        per_100g.get(k) is not None
        for k in ("energy_kj", "sugars_g", "saturated_fat_g", "salt_g", "protein_g")
    )

    sugars = per_100g.get("sugars_g") or 0.0
    sat_fat = per_100g.get("saturated_fat_g") or 0.0
    trans_fat = per_100g.get("trans_fat_g") or 0.0
    salt = per_100g.get("salt_g") or 0.0
    sodium_mg = salt * 400.0
    fibre = per_100g.get("fibre_g") or 0.0
    protein = per_100g.get("protein_g") or 0.0
    energy_kcal = round((per_100g.get("energy_kj") or 0.0) / 4.184)

    ing_text = " ".join(ingredients).lower()
    allergen_names = {a.allergen.lower() for a in allergens}
    conditions = [c.lower() for c in (user.medical_conditions_json or [])]
    goal = (user.fitness_goal or "general_wellness").lower()
    bmi = _compute_bmi(user.weight_kg, user.height_cm)

    # Ingredient-level pattern detection (crucial when nutrition table is missing)
    refined_carbs = _find_matching_terms(
        ing_text,
        ("maida", "refined wheat", "rice meal", "rice flour", "corn meal", "corn flour", "maltodextrin", "starch"),
    )
    added_sugars = _find_matching_terms(
        ing_text,
        ("sugar", "sucrose", "fructose", "glucose syrup", "corn syrup", "dextrose", "jaggery", "invert syrup"),
    )
    heavy_fats = _find_matching_terms(
        ing_text,
        ("palm oil", "palmolein", "hydrogenated", "vegetable oil", "shortening", "butter", "ghee"),
    )
    salt_terms = _find_matching_terms(ing_text, ("salt", "iodised salt", "black salt", "sodium", "msg", "e621"))
    whole_foods = _find_matching_terms(
        ing_text,
        ("oats", "whole grain", "whole wheat", "almond", "walnut", "peanut", "chia", "flax", "whey", "lentil", "chickpea", "gram"),
    )

    hard_avoid = False
    limit_triggers = 0
    impacts: list[str] = []
    safe_grams: int | None = None

    def cap_grams(g: int) -> None:
        nonlocal safe_grams
        safe_grams = g if safe_grams is None else min(safe_grams, g)

    # 1. Hard allergen / intolerance stops
    if any("celiac" in c or "gluten" in c for c in conditions):
        if any("gluten" in a or "wheat" in a for a in allergen_names) or "maida" in ing_text or "wheat" in ing_text:
            hard_avoid = True
            cap_grams(0)
            impacts.append("AVOID (Celiac / Gluten): Contains wheat/gluten ingredients.")

    if any("lactose" in c for c in conditions):
        if any("milk" in a for a in allergen_names) or any(t in ing_text for t in ("milk", "whey", "lactose", "butter")):
            hard_avoid = True
            cap_grams(0)
            impacts.append("AVOID (Lactose Intolerance): Contains dairy/milk-derived ingredients.")

    if any("nut" in c or "peanut" in c for c in conditions):
        if any("nut" in a or "peanut" in a for a in allergen_names):
            hard_avoid = True
            cap_grams(0)
            impacts.append("AVOID (Nut/Peanut Allergy): Contains or processed with peanuts/tree nuts.")

    # 2. Metabolic & hormonal conditions: PCOD/PCOS & Diabetes
    has_pcos = any("pcod" in c or "pcos" in c for c in conditions)
    has_diabetes = any("diabet" in c for c in conditions)
    if has_pcos or has_diabetes:
        cond_label = "PCOD/PCOS & Diabetes" if (has_pcos and has_diabetes) else ("PCOD/PCOS" if has_pcos else "Diabetes")
        if has_nutrition:
            if sugars > 15.0 or trans_fat > 0.5:
                hard_avoid = True
                cap_grams(0)
                impacts.append(
                    f"Avoid for {cond_label}: High sugar ({sugars:.1f}g/100g) or trans fat ({trans_fat:.1f}g/100g) spikes insulin."
                )
            elif sugars > 6.0 or refined_carbs or added_sugars:
                limit_triggers += 1
                calc_g = max(15, min(35, int((12.0 / max(sugars, 4.0)) * 100))) if sugars > 0 else 25
                cap_grams(calc_g)
                triggers = ", ".join(refined_carbs[:3] + added_sugars[:2]) or f"{sugars:.1f}g sugar/100g"
                impacts.append(
                    f"Limit for {cond_label}: Contains glycemic triggers ({triggers}). Keep portion <= {calc_g}g."
                )
            else:
                impacts.append(
                    f"Insulin-friendly ({cond_label}): Low sugars ({sugars:.1f}g/100g) and {fibre:.1f}g/100g fibre."
                )
        else:
            if refined_carbs or added_sugars:
                limit_triggers += 1
                cap_grams(25)
                found = ", ".join(dict.fromkeys(refined_carbs[:3] + added_sugars[:2]))
                impacts.append(
                    f"Limit for {cond_label}: Ingredients include refined/glycemic carbs ({found}), which raise blood glucose and insulin even without a nutrition table."
                )
            elif whole_foods:
                impacts.append(
                    f"Generally supportive for {cond_label}: Whole-food base ({', '.join(whole_foods[:3])}) with no refined sugar or maida listed."
                )

    # 3. Hypertension / Kidney Care
    if any("hypertension" in c or "blood pressure" in c or "kidney" in c for c in conditions):
        if has_nutrition:
            if sodium_mg > 500 or salt > 1.25:
                limit_triggers += 1
                calc_g = max(15, min(30, int((250.0 / max(sodium_mg, 1.0)) * 100)))
                cap_grams(calc_g)
                impacts.append(
                    f"High Sodium Alert ({round(sodium_mg)}mg/100g): Can raise blood pressure or strain kidneys. Keep under {calc_g}g."
                )
            else:
                impacts.append(f"Sodium is moderate/low ({round(sodium_mg)}mg/100g).")
        elif salt_terms:
            limit_triggers += 1
            cap_grams(25)
            impacts.append(
                f"Watch sodium for Blood Pressure/Kidney Care: Contains {', '.join(salt_terms[:3])}. Scan the nutrition table to confirm exact mg."
            )

    # 4. Cholesterol / Fatty Liver / Thyroid
    if any("cholesterol" in c or "heart" in c or "fatty liver" in c for c in conditions):
        if (has_nutrition and (sat_fat > 5.0 or trans_fat > 0.5)) or heavy_fats:
            limit_triggers += 1
            cap_grams(25)
            fat_note = f"{sat_fat:.1f}g/100g sat fat" if has_nutrition else ", ".join(heavy_fats[:2])
            impacts.append(
                f"Limit for Heart/Liver: {fat_note} can negatively affect LDL cholesterol and liver fat."
            )

    if any("thyroid" in c for c in conditions) and "soy" in ing_text:
        limit_triggers += 1
        impacts.append("Thyroid note: Contains soy; avoid eating close to thyroid medication timing.")

    # 5. Fitness / Gym Goals
    if "muscle" in goal or "gym" in goal:
        if has_nutrition:
            if protein >= 12.0:
                gym_fit = f"Strong gym/muscle-gain fit: {protein:.1f}g protein per 100g supports muscle recovery ({energy_kcal} kcal/100g)."
            else:
                gym_fit = f"Low protein density for muscle gain ({protein:.1f}g protein vs {energy_kcal} kcal/100g). Pair with a lean protein source."
        elif any(t in ing_text for t in ("whey", "casein", "protein", "peanut", "almond", "gram", "oats")):
            gym_fit = f"Contains protein/energy ingredients ({', '.join(whole_foods[:3])}); scan the nutrition table for exact protein grams."
        else:
            gym_fit = "Mainly carbohydrate/oil-based ingredients; low value for muscle-building protein targets."
    elif "fat_loss" in goal or "loss" in goal:
        if has_nutrition and (energy_kcal > 400 or sugars > 10):
            limit_triggers += 1
            cap_grams(25)
            gym_fit = f"Calorie-dense for fat loss ({energy_kcal} kcal/100g). Strictly weigh portions (<= {safe_grams}g)."
        elif not has_nutrition and (refined_carbs or heavy_fats):
            limit_triggers += 1
            cap_grams(25)
            gym_fit = "Contains refined carbs/oils which are typically calorie-dense; keep portions small for fat loss."
        else:
            gym_fit = f"Reasonable fit for fat loss ({energy_kcal} kcal/100g, {fibre:.1f}g fibre)." if has_nutrition else "Looks light based on ingredients."
    else:
        if has_nutrition:
            gym_fit = f"Provides {energy_kcal} kcal, {protein:.1f}g protein, and {fibre:.1f}g fibre per 100g."
        else:
            gym_fit = f"Evaluated from {len(ingredients)} listed ingredients (scan the nutrition table for exact calories & macros)."

    # 6. Overall verdict
    grade = score_result.get("score_grade", "C")
    if hard_avoid:
        verdict = "Avoid"
        safe_grams = 0
        headline = f"Avoid {product_name} based on your health profile."
        safe_advice = "0g recommended — avoid this product due to your medical/allergy triggers."
    elif limit_triggers > 0 or (has_nutrition and grade in ("D", "E")):
        verdict = "Limit"
        safe_grams = safe_grams or 25
        headline = f"Consume {product_name} only in small portions (<= {safe_grams}g)."
        safe_advice = f"Safe occasional cap: up to {safe_grams}g per day, paired with fibre or protein to blunt glucose spikes."
    else:
        verdict = "Safe"
        safe_grams = None
        headline = f"{product_name} fits well with your health & fitness profile."
        safe_advice = "Normal serving size is safe within your daily calorie and macro targets."

    if not impacts:
        if whole_foods:
            impacts.append(f"Key whole-food ingredients noted: {', '.join(whole_foods[:4])}. No condition conflicts flagged.")
        else:
            impacts.append("No specific condition conflicts flagged from the extracted nutrients/ingredients.")

    alt_tip = (
        "Swap for roasted nuts/seeds, plain Greek yogurt, or unsweetened whole-grain snacks."
        if verdict != "Safe"
        else "Pair with fresh fruit, vegetables, or water for balanced nutrition."
    )

    return CustomHealthReportOut(
        verdict=verdict,
        headline=headline,
        safe_serving_advice=safe_advice,
        safe_serving_grams=safe_grams,
        bmi=bmi,
        condition_impacts=impacts,
        gym_fitness_fit=gym_fit,
        better_alternative_tip=alt_tip,
        source="deterministic",
    )


def generate_custom_health_report(
    user: User,
    product_name: str,
    ingredients: list[str],
    score_result: dict[str, Any],
    allergens: list[AllergenHit],
) -> CustomHealthReportOut:
    """
    Generate a personalized health/fitness report using deterministic clinical rules
    enriched by Google Gemini 3.5 Flash Lite when GEMINI_API_KEY is configured.
    """
    baseline = _deterministic_health_report(user, product_name, ingredients, score_result, allergens)
    settings = get_settings()

    if not settings.gemini_api_key:
        return baseline

    try:
        from google import genai

        client = genai.Client(api_key=settings.gemini_api_key)
        profile_summary = {
            "gender": user.gender,
            "weight_kg": user.weight_kg,
            "height_cm": user.height_cm,
            "bmi": baseline.bmi,
            "fitness_goal": user.fitness_goal,
            "medical_conditions": user.medical_conditions_json or [],
            "custom_notes": user.custom_health_notes,
        }
        product_summary = {
            "product_name": product_name,
            "nutri_score_grade": score_result.get("score_grade"),
            "score_numeric": score_result.get("score_numeric"),
            "per_100g": score_result.get("per_100g"),
            "ingredients": ingredients[:40],
            "allergens": [a.allergen for a in allergens],
            "deterministic_baseline": baseline.model_dump(),
        }
        prompt = (
            "You are a clinical nutrition & fitness advisor. Generate a deeply personalized food report.\n"
            "Rules:\n"
            "- Never override a deterministic 'Avoid' verdict when an allergen/celiac/lactose conflict exists.\n"
            "- Analyze BOTH the nutrition table AND the actual ingredient list (e.g. rice meal, corn meal, maida, maltodextrin, palm oil, added sugar, E-numbers).\n"
            "- If nutrition values are null/missing, explicitly evaluate the ingredients for the user's medical conditions & gym goals—do NOT claim 0g sugar or 0 kcal.\n"
            "- Give concrete, practical safe-serving gram guidance and explain WHY for each medical condition or gym goal.\n"
            "- Keep each field concise, specific to this product, and plain-language.\n\n"
            f"User Profile: {json.dumps(profile_summary)}\n"
            f"Product Data: {json.dumps(product_summary)}"
        )

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config={
                "response_mime_type": "application/json",
                "response_schema": _GeminiHealthSchema,
            },
        )
        parsed = response.parsed
        if parsed:
            final_verdict = "Avoid" if baseline.verdict == "Avoid" else parsed.verdict
            if final_verdict not in ("Safe", "Limit", "Avoid"):
                final_verdict = baseline.verdict

            return CustomHealthReportOut(
                verdict=final_verdict,
                headline=parsed.headline,
                safe_serving_advice=parsed.safe_serving_advice,
                safe_serving_grams=baseline.safe_serving_grams,
                bmi=baseline.bmi,
                condition_impacts=parsed.condition_impacts[:5] or baseline.condition_impacts,
                gym_fitness_fit=parsed.gym_fitness_fit,
                better_alternative_tip=parsed.better_alternative_tip,
                source="gemini_3.5_flash_lite",
            )
    except Exception as exc:
        logger.warning("Gemini health report failed, using deterministic fallback: %s", exc)

    return baseline
