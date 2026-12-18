"""Hybrid personalized health & fitness advisor (deterministic clinical rules + Gemini AI),
compensation steps, allergy-safe swap recommendations with shopping search links, and product Q&A."""

import json
import logging
from typing import Any
from urllib.parse import quote_plus
from pydantic import BaseModel, Field

from api.config import get_settings
from api.models import User
from api.schemas import AllergenHit, CustomHealthReportOut, RecommendedSwapOut
from api.services.allergens import (
    ARTIFICIAL_COLOUR_TERMS,
    DAIRY_TERMS,
    EGG_TERMS,
    JAIN_AVOID_TERMS,
    NON_VEG_TERMS,
    PALM_OIL_TERMS,
    word_match_terms,
)

logger = logging.getLogger(__name__)


class _GeminiHealthSchema(BaseModel):
    verdict: str = Field(description="One of: Safe, Limit, Avoid")
    headline: str = Field(description="Short 1-sentence verdict headline.")
    safe_serving_advice: str = Field(description="Practical guidance on how much is safe to eat per day.")
    condition_impacts: list[str] = Field(description="2-4 bullet points explaining impact on user's medical conditions or general health.")
    compensation_tips: list[str] = Field(description="2-3 practical steps to balance/compensate if eaten (never suggest compensating for an allergen/celiac trigger).")
    gym_fitness_fit: str = Field(description="How this fits the user's fitness goal or general nutrition balance.")
    better_alternative_tip: str = Field(description="One actionable swap or pairing tip.")


def build_shopping_links(query: str) -> dict[str, str]:
    """Generate clean search URLs for Indian e-commerce & quick-commerce apps (no scraping needed)."""
    cleaned = (query or "").strip()
    if not cleaned:
        return {}
    encoded = quote_plus(cleaned)
    return {
        "amazon": f"https://www.amazon.in/s?k={encoded}",
        "swiggy": f"https://www.swiggy.com/instamart/search?query={encoded}",
        "blinkit": f"https://blinkit.com/s/?q={encoded}",
        "zomato": f"https://www.zomato.com/search?q={encoded}",
        "bigbasket": f"https://www.bigbasket.com/ps/?q={encoded}",
    }


# Curated everyday swap catalog tagged with allergen/dietary flags so we NEVER recommend unsafe swaps
_SWAP_CATALOG: list[dict[str, Any]] = [
    {
        "name": "Roasted Makhana (Fox Nuts)",
        "reason": "Light, crunchy, low-GI snack with far less saturated fat and sugar.",
        "search_query": "roasted makhana plain salted",
        "categories": {"snack", "sweet", "general", "salty"},
        "tags": {"gluten_free", "dairy_free", "nut_free", "vegan", "vegetarian", "jain", "kidney_caution_low_salt"},
    },
    {
        "name": "Roasted Chickpeas (Bhuna Chana)",
        "reason": "High plant protein and fibre to blunt blood sugar spikes and keep you full.",
        "search_query": "roasted chana unsalted",
        "categories": {"snack", "salty", "general", "protein"},
        "tags": {"gluten_free", "dairy_free", "nut_free", "vegan", "vegetarian", "jain"},
    },
    {
        "name": "Plain Unsweetened Greek Yogurt",
        "reason": "High protein and low sugar — ideal swap for creamy or sweet snacks.",
        "search_query": "unsweetened greek yogurt plain",
        "categories": {"sweet", "snack", "protein", "general"},
        "tags": {"gluten_free", "nut_free", "vegetarian", "jain"},
    },
    {
        "name": "Whole Grain Rolled Oats",
        "reason": "Rich in beta-glucan soluble fibre that supports cholesterol and steady energy.",
        "search_query": "rolled oats plain unsweetened",
        "categories": {"sweet", "snack", "general", "breakfast"},
        "tags": {"dairy_free", "nut_free", "vegan", "vegetarian", "jain"},
    },
    {
        "name": "Roasted Almonds & Walnuts (Unsalted)",
        "reason": "Healthy fats and protein with virtually zero sugar — great for PCOD/Diabetes.",
        "search_query": "unsalted roasted almonds walnuts",
        "categories": {"sweet", "snack", "general", "protein"},
        "tags": {"gluten_free", "dairy_free", "vegan", "vegetarian", "jain", "contains_nuts"},
    },
    {
        "name": "Unsweetened Sparkling Water with Lime",
        "reason": "Zero sugar, zero calories alternative to sodas and sweetened juices.",
        "search_query": "unsweetened sparkling water lime",
        "categories": {"beverage", "sweet"},
        "tags": {"gluten_free", "dairy_free", "nut_free", "vegan", "vegetarian", "jain"},
    },
    {
        "name": "Plain Coconut Water (No Added Sugar)",
        "reason": "Refreshing light drink without refined sugars or artificial colours.",
        "search_query": "unsweetened coconut water",
        "categories": {"beverage"},
        "tags": {"gluten_free", "dairy_free", "nut_free", "vegan", "vegetarian", "jain", "kidney_avoid_potassium"},
    },
    {
        "name": "Roasted Pumpkin & Sunflower Seeds",
        "reason": "Nut-free, dairy-free crunch rich in magnesium, fibre, and healthy fats.",
        "search_query": "roasted pumpkin sunflower seeds unsalted",
        "categories": {"snack", "salty", "general", "protein"},
        "tags": {"gluten_free", "dairy_free", "nut_free", "vegan", "vegetarian", "jain"},
    },
    {
        "name": "Dark Chocolate (70%+ Cocoa, Low Sugar)",
        "reason": "Satisfies chocolate cravings with much less sugar and palm oil.",
        "search_query": "70 percent dark chocolate bar",
        "categories": {"sweet"},
        "tags": {"gluten_free", "nut_free", "vegetarian", "jain", "dairy_free"},
    },
]


def _pick_safe_swaps(
    product_category: str,
    sugar_high: bool,
    salt_high: bool,
    conditions: list[str],
    diet_prefs: list[str],
    limit: int = 3,
) -> list[RecommendedSwapOut]:
    is_celiac = any("celiac" in c or "gluten" in c for c in conditions)
    is_lactose = any("lactose" in c for c in conditions)
    is_nut_allergy = any("nut" in c or "peanut" in c for c in conditions)
    is_kidney = any("kidney" in c for c in conditions)
    wants_vegan = "vegan" in diet_prefs
    wants_jain = "jain" in diet_prefs

    target_buckets: set[str] = set()
    if product_category == "beverage":
        target_buckets.add("beverage")
    if sugar_high:
        target_buckets.add("sweet")
    if salt_high:
        target_buckets.add("salty")
    if not target_buckets:
        target_buckets.update({"snack", "general"})

    picked: list[RecommendedSwapOut] = []
    for item in _SWAP_CATALOG:
        tags = item["tags"]
        if is_celiac and "gluten_free" not in tags:
            continue
        if (is_lactose or wants_vegan) and "dairy_free" not in tags:
            continue
        if is_nut_allergy and "contains_nuts" in tags:
            continue
        if is_kidney and "kidney_avoid_potassium" in tags:
            continue
        if wants_vegan and "vegan" not in tags:
            continue
        if wants_jain and "jain" not in tags:
            continue
        if not (item["categories"] & target_buckets):
            continue

        picked.append(
            RecommendedSwapOut(
                name=item["name"],
                reason=item["reason"],
                search_query=item["search_query"],
                links=build_shopping_links(item["search_query"]),
            )
        )
        if len(picked) >= limit:
            break

    # Fallback safe swap if strict filters left < 1 result
    if not picked:
        fallback_q = "plain roasted makhana unsalted"
        picked.append(
            RecommendedSwapOut(
                name="Roasted Makhana (Fox Nuts)",
                reason="Simple, allergen-light whole-food snack with minimal additives.",
                search_query=fallback_q,
                links=build_shopping_links(fallback_q),
            )
        )
    return picked


def _compute_bmi(weight_kg: float | None, height_cm: float | None) -> float | None:
    if not weight_kg or not height_cm or height_cm <= 0:
        return None
    h_m = height_cm / 100.0
    return round(weight_kg / (h_m * h_m), 1)


def _format_portion_equivalent(safe_grams: int | None, serving_size: str = "") -> str:
    if safe_grams is None:
        return "Standard serving size"
    if safe_grams == 0:
        return "0g — skip this product"
    import re

    m = re.search(r"(\d+(?:\.\d+)?)\s*(g|gm|grams|ml)\b", serving_size or "", re.IGNORECASE)
    if m:
        srv = float(m.group(1))
        unit = m.group(2).lower()
        if srv > 0:
            frac = safe_grams / srv
            if 0.4 <= frac <= 0.6:
                return f"About half a serving (≈ {safe_grams}{unit})"
            if 0.8 <= frac <= 1.2:
                return f"About 1 serving (≈ {safe_grams}{unit})"
            if frac < 0.4:
                return f"Roughly {max(1, round(frac * 100))}% of one pack/serving (≈ {safe_grams}{unit})"
            return f"Up to {frac:.1f} servings (≈ {safe_grams}{unit})"
    return f"About {safe_grams}g (small handful / few bites)"


def _profile_from_source(
    user: User | None,
    profile_override: dict[str, Any] | None = None,
    use_personalized: bool = True,
) -> dict[str, Any]:
    if not use_personalized:
        return {
            "label": "General",
            "gender": "prefer_not_to_say",
            "weight_kg": None,
            "height_cm": None,
            "fitness_goal": "general_wellness",
            "medical_conditions": [],
            "dietary_preferences": [],
            "custom_avoid_ingredients": [],
            "custom_health_notes": "",
            "is_personalized": False,
        }
    if profile_override:
        return {
            "label": profile_override.get("name") or "Profile",
            "gender": profile_override.get("gender") or "prefer_not_to_say",
            "weight_kg": profile_override.get("weight_kg"),
            "height_cm": profile_override.get("height_cm"),
            "fitness_goal": profile_override.get("fitness_goal") or "general_wellness",
            "medical_conditions": list(profile_override.get("medical_conditions") or []),
            "dietary_preferences": list(profile_override.get("dietary_preferences") or []),
            "custom_avoid_ingredients": list(profile_override.get("custom_avoid_ingredients") or []),
            "custom_health_notes": profile_override.get("custom_health_notes") or "",
            "is_personalized": True,
        }
    if user is None:
        return {
            "label": "Guest",
            "gender": "prefer_not_to_say",
            "weight_kg": None,
            "height_cm": None,
            "fitness_goal": "general_wellness",
            "medical_conditions": [],
            "dietary_preferences": [],
            "custom_avoid_ingredients": [],
            "custom_health_notes": "",
            "is_personalized": False,
        }
    return {
        "label": user.username or "You",
        "gender": user.gender,
        "weight_kg": user.weight_kg,
        "height_cm": user.height_cm,
        "fitness_goal": user.fitness_goal,
        "medical_conditions": list(user.medical_conditions_json or []),
        "dietary_preferences": list(getattr(user, "dietary_preferences_json", None) or []),
        "custom_avoid_ingredients": list(getattr(user, "custom_avoid_json", None) or []),
        "custom_health_notes": user.custom_health_notes or "",
        "is_personalized": True,
    }


def _deterministic_health_report(
    profile: dict[str, Any],
    product_name: str,
    ingredients: list[str],
    score_result: dict[str, Any],
    allergens: list[AllergenHit],
    serving_size: str = "100g",
) -> CustomHealthReportOut:
    """Compute a deterministic report with safe-serving cap, compensation steps, and safe swaps."""
    per_100g = score_result.get("per_100g") or {}
    product_category = score_result.get("product_category") or "general"
    has_nutrition = any(
        per_100g.get(k) is not None
        for k in ("energy_kj", "sugars_g", "saturated_fat_g", "salt_g", "protein_g", "fibre_g")
    )

    sugars = per_100g.get("sugars_g") or 0.0
    sat_fat = per_100g.get("saturated_fat_g") or 0.0
    trans_fat = per_100g.get("trans_fat_g") or 0.0
    salt = per_100g.get("salt_g") or 0.0
    sodium_mg = salt * 400.0
    fibre = per_100g.get("fibre_g") or 0.0
    protein = per_100g.get("protein_g") or 0.0
    energy_kcal = round((per_100g.get("energy_kj") or 0.0) / 4.184)

    ing_text = " | ".join(ingredients).lower()
    contains_allergens = {a.allergen.lower() for a in allergens if getattr(a, "severity", "contains") == "contains"}
    trace_allergens = {a.allergen.lower() for a in allergens if getattr(a, "severity", "contains") == "may_contain"}
    conditions = [c.lower() for c in profile["medical_conditions"]]
    diet_prefs = [d.lower() for d in profile["dietary_preferences"]]
    custom_avoids = [c.strip() for c in profile["custom_avoid_ingredients"] if c and c.strip()]
    goal = (profile["fitness_goal"] or "general_wellness").lower()
    bmi = _compute_bmi(profile["weight_kg"], profile["height_cm"])
    is_personalized = bool(profile.get("is_personalized", True))

    refined_carbs = word_match_terms(
        ing_text,
        ("maida", "refined wheat", "rice meal", "rice flour", "corn meal", "corn flour", "maltodextrin", "starch"),
    )
    added_sugars = word_match_terms(
        ing_text,
        ("sugar", "sucrose", "fructose", "glucose syrup", "corn syrup", "dextrose", "jaggery", "invert syrup", "hfcs"),
    )
    heavy_fats = word_match_terms(
        ing_text,
        ("palm oil", "palmolein", "hydrogenated", "vegetable oil", "shortening", "butter", "ghee"),
    )
    salt_terms = word_match_terms(ing_text, ("salt", "iodised salt", "black salt", "sodium", "msg", "e621"))
    whole_foods = word_match_terms(
        ing_text,
        ("oats", "whole grain", "whole wheat", "almond", "walnut", "peanut", "chia", "flax", "whey", "lentil", "chickpea", "gram flour"),
    )

    hard_avoid = False
    allergen_hard_stop = False
    limit_triggers = 0
    impacts: list[str] = []
    safe_grams: int | None = None

    sugar_high = (has_nutrition and sugars > 10.0) or bool(added_sugars) or bool(refined_carbs)
    salt_high = (has_nutrition and sodium_mg > 450) or bool(salt_terms and not has_nutrition)
    fat_high = (has_nutrition and (sat_fat > 5.0 or trans_fat > 0.5)) or bool(heavy_fats and not has_nutrition)
    has_kidney = any("kidney" in c for c in conditions)

    def cap_grams(g: int) -> None:
        nonlocal safe_grams
        safe_grams = g if safe_grams is None else min(safe_grams, g)

    # 1. Hard allergen / intolerance stops (only when personalized mode is enabled)
    if any("celiac" in c or "gluten" in c for c in conditions):
        if any("gluten" in a or "wheat" in a for a in contains_allergens) or word_match_terms(ing_text, ("maida", "wheat", "gluten", "barley", "rye")):
            hard_avoid = True
            allergen_hard_stop = True
            cap_grams(0)
            impacts.append("AVOID (Celiac / Gluten): Contains wheat/gluten ingredients.")
        elif any("gluten" in a or "wheat" in a for a in trace_allergens):
            limit_triggers += 1
            impacts.append("CAUTION (Celiac / Gluten): Label notes possible gluten traces (may contain).")

    if any("lactose" in c for c in conditions):
        if any("milk" in a for a in contains_allergens) or word_match_terms(ing_text, ("milk", "whey", "lactose", "butter")):
            hard_avoid = True
            allergen_hard_stop = True
            cap_grams(0)
            impacts.append("AVOID (Lactose Intolerance): Contains dairy/milk-derived ingredients.")
        elif any("milk" in a for a in trace_allergens):
            limit_triggers += 1
            impacts.append("CAUTION (Lactose Intolerance): May contain milk traces.")

    if any("nut" in c or "peanut" in c for c in conditions):
        if any("nut" in a or "peanut" in a for a in contains_allergens):
            hard_avoid = True
            allergen_hard_stop = True
            cap_grams(0)
            impacts.append("AVOID (Nut/Peanut Allergy): Contains peanuts or tree nuts.")
        elif any("nut" in a or "peanut" in a for a in trace_allergens):
            hard_avoid = True
            allergen_hard_stop = True
            cap_grams(0)
            impacts.append("AVOID (Nut/Peanut Allergy): Processed on equipment with possible nut/peanut traces.")

    # 1b. Dietary preferences & custom avoid list
    if "vegan" in diet_prefs:
        hits = word_match_terms(ing_text, NON_VEG_TERMS + EGG_TERMS + DAIRY_TERMS)
        if hits:
            hard_avoid = True
            cap_grams(0)
            impacts.append(f"AVOID (Vegan): Contains non-vegan ingredient(s): {', '.join(hits[:3])}.")
    elif "vegetarian" in diet_prefs:
        hits = word_match_terms(ing_text, NON_VEG_TERMS + EGG_TERMS)
        if hits:
            hard_avoid = True
            cap_grams(0)
            impacts.append(f"AVOID (Vegetarian): Contains non-vegetarian ingredient(s): {', '.join(hits[:3])}.")
    elif "eggless" in diet_prefs:
        hits = word_match_terms(ing_text, EGG_TERMS)
        if hits:
            hard_avoid = True
            cap_grams(0)
            impacts.append(f"AVOID (Eggless): Contains egg ingredient(s): {', '.join(hits[:3])}.")

    if "jain" in diet_prefs:
        hits = word_match_terms(ing_text, NON_VEG_TERMS + EGG_TERMS + JAIN_AVOID_TERMS)
        if hits:
            hard_avoid = True
            cap_grams(0)
            impacts.append(f"AVOID (Jain): Contains restricted ingredient(s): {', '.join(hits[:3])}.")

    if "palm_oil_free" in diet_prefs:
        hits = word_match_terms(ing_text, PALM_OIL_TERMS)
        if hits:
            hard_avoid = True
            cap_grams(0)
            impacts.append(f"AVOID (Palm-Oil Free): Contains {', '.join(hits[:2])}.")

    if "no_artificial_colours" in diet_prefs:
        hits = word_match_terms(ing_text, ARTIFICIAL_COLOUR_TERMS)
        if hits:
            limit_triggers += 1
            impacts.append(f"Flag (Artificial Colours): Contains {', '.join(hits[:3])}.")

    if "halal" in diet_prefs:
        hits = word_match_terms(ing_text, ("pork", "lard", "bacon", "ham", "gelatin", "gelatine", "alcohol", "wine", "rum"))
        if hits:
            hard_avoid = True
            cap_grams(0)
            impacts.append(f"AVOID (Halal check): Verify source of {', '.join(hits[:3])}.")

    if custom_avoids:
        matched_custom = word_match_terms(ing_text, custom_avoids)
        if matched_custom:
            hard_avoid = True
            cap_grams(0)
            impacts.append(f"AVOID (Custom Avoid List): Contains {', '.join(matched_custom[:4])}.")

    # 2. Metabolic & hormonal conditions: PCOD/PCOS & Diabetes
    has_pcos = any("pcod" in c or "pcos" in c for c in conditions)
    has_diabetes = any("diabet" in c for c in conditions)
    if has_pcos or has_diabetes:
        cond_label = "PCOD/PCOS & Diabetes" if (has_pcos and has_diabetes) else ("PCOD/PCOS" if has_pcos else "Diabetes")
        if has_nutrition:
            if (per_100g.get("sugars_g") is not None and sugars > 15.0) or trans_fat > 0.5:
                hard_avoid = True
                cap_grams(0)
                impacts.append(
                    f"Avoid for {cond_label}: High sugar ({sugars:.1f}g/100g) or trans fat ({trans_fat:.1f}g/100g) spikes insulin."
                )
            elif (per_100g.get("sugars_g") is not None and sugars > 6.0) or refined_carbs or added_sugars:
                limit_triggers += 1
                calc_g = max(15, min(35, int((12.0 / max(sugars, 4.0)) * 100))) if sugars > 0 else 25
                cap_grams(calc_g)
                triggers = ", ".join(list(dict.fromkeys(refined_carbs[:3] + added_sugars[:2]))) or f"{sugars:.1f}g sugar/100g"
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
        if has_nutrition and per_100g.get("salt_g") is not None:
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
        if (has_nutrition and ((per_100g.get("saturated_fat_g") is not None and sat_fat > 5.0) or trans_fat > 0.5)) or heavy_fats:
            limit_triggers += 1
            cap_grams(25)
            fat_note = f"{sat_fat:.1f}g/100g sat fat" if (has_nutrition and per_100g.get("saturated_fat_g") is not None) else ", ".join(heavy_fats[:2])
            impacts.append(
                f"Limit for Heart/Liver: {fat_note} can negatively affect LDL cholesterol and liver fat."
            )

    if any("thyroid" in c for c in conditions) and word_match_terms(ing_text, ("soy", "soya", "soybean", "soy lecithin")):
        limit_triggers += 1
        impacts.append("Thyroid note: Contains soy; avoid eating close to thyroid medication timing.")

    # 5. Fitness / Gym Goals (or General Nutrition overview when not personalized)
    if not is_personalized:
        if has_nutrition:
            gym_fit = f"General profile: {energy_kcal} kcal, {protein:.1f}g protein, {sugars:.1f}g sugars, and {fibre:.1f}g fibre per 100g."
        else:
            gym_fit = f"General ingredient view ({len(ingredients)} ingredients). Scan the nutrition table for exact calories & macros."
    elif "muscle" in goal or "gym" in goal:
        if has_nutrition and per_100g.get("protein_g") is not None:
            if protein >= 12.0:
                gym_fit = f"Strong gym/muscle-gain fit: {protein:.1f}g protein per 100g supports muscle recovery ({energy_kcal} kcal/100g)."
            else:
                gym_fit = f"Low protein density for muscle gain ({protein:.1f}g protein vs {energy_kcal} kcal/100g). Pair with a lean protein source."
        elif word_match_terms(ing_text, ("whey", "casein", "protein", "peanut", "almond", "gram flour", "oats")):
            gym_fit = f"Contains protein/energy ingredients ({', '.join(whole_foods[:3]) or 'protein source'}); scan the nutrition table for exact protein grams."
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
            gym_fit = f"Reasonable fit for fat loss ({energy_kcal} kcal/100g, {fibre:.1f}g fibre)." if has_nutrition else "Looks relatively light based on ingredients."
    elif "keto" in diet_prefs:
        if added_sugars or refined_carbs or (has_nutrition and sugars > 5.0):
            limit_triggers += 1
            cap_grams(20)
            gym_fit = "Not keto-friendly due to sugars or refined carbohydrates."
        else:
            gym_fit = "Appears low-sugar based on available data; confirm total net carbs on the label."
    else:
        if has_nutrition:
            gym_fit = f"Provides {energy_kcal} kcal, {protein:.1f}g protein, and {fibre:.1f}g fibre per 100g."
        else:
            gym_fit = f"Evaluated from {len(ingredients)} listed ingredients (scan the nutrition table for exact calories & macros)."

    # 6. General nutrition bullets when non-personalized
    if not is_personalized and not impacts:
        if has_nutrition:
            if sugars > 15.0:
                limit_triggers += 1
                cap_grams(25)
                impacts.append(f"High sugar content ({sugars:.1f}g/100g). Best enjoyed occasionally in small portions.")
            if sodium_mg > 600:
                limit_triggers += 1
                cap_grams(30)
                impacts.append(f"High sodium ({round(sodium_mg)}mg/100g). Keep portions mindful.")
            if sat_fat > 5.0 or trans_fat > 0.5:
                limit_triggers += 1
                impacts.append(f"Notable saturated/trans fat ({sat_fat:.1f}g sat / {trans_fat:.1f}g trans per 100g).")
        if not impacts:
            impacts.append("General overview generated without your personal medical conditions.")

    # 7. Overall verdict
    grade = score_result.get("score_grade", "N/A")
    if hard_avoid:
        verdict = "Avoid"
        safe_grams = 0
        headline = (
            f"Avoid {product_name} based on your health profile."
            if is_personalized
            else f"Limit {product_name} — poor general nutrition profile."
        )
        safe_advice = (
            "0g recommended — avoid this product due to your allergy, celiac, or intolerance trigger."
            if allergen_hard_stop
            else "0g recommended — avoid this product due to your medical, dietary, or custom-avoid settings."
        )
    elif limit_triggers > 0 or (has_nutrition and grade in ("D", "E")):
        verdict = "Limit"
        safe_grams = safe_grams or 25
        headline = (
            f"Consume {product_name} only in small portions (<= {safe_grams}g)."
            if is_personalized
            else f"Enjoy {product_name} occasionally in small portions (<= {safe_grams}g)."
        )
        safe_advice = f"Safe occasional cap: up to {safe_grams}g per day, paired with fibre or protein."
    elif grade == "N/A" and not has_nutrition:
        verdict = "Limit"
        safe_grams = None
        headline = f"Nutrition table missing for {product_name} — check serving sizes carefully."
        safe_advice = "Scan or enter the nutrition facts table for exact calorie, sugar, and sodium limits."
    else:
        verdict = "Safe"
        safe_grams = None
        headline = (
            f"{product_name} fits well with your health & fitness profile."
            if is_personalized
            else f"{product_name} has a generally balanced nutrition profile."
        )
        safe_advice = "A standard serving size fits well in a balanced daily diet."

    if not impacts:
        if whole_foods:
            impacts.append(f"Key whole-food ingredients noted: {', '.join(whole_foods[:4])}. No condition conflicts flagged.")
        else:
            impacts.append("No specific condition conflicts flagged from the extracted nutrients/ingredients.")

    # 8. Compensation guidance (strictly safe for allergies & kidney care)
    can_compensate = not allergen_hard_stop
    comp_tips: list[str] = []
    if allergen_hard_stop:
        comp_tips.append(
            "You cannot compensate for an allergy, celiac, or severe intolerance trigger after eating it. "
            "Do not consume this product — seek medical help right away if you experience any reaction."
        )
    else:
        if sugar_high:
            comp_tips.append("Take a brisk 10–15 minute walk shortly after eating to help muscles absorb blood glucose.")
            comp_tips.append("Pair with protein or fibre (e.g. plain dal, boiled eggs, or salad) and keep your next meal lower in refined carbs.")
        if salt_high:
            comp_tips.append("Drink an extra 1–2 glasses of plain water and skip added salt or pickles in your next meal.")
            if not has_kidney:
                comp_tips.append("Include fresh vegetables or fruit later in the day to help balance sodium intake.")
            else:
                comp_tips.append("Kidney Care note: avoid adding high-potassium supplements or drinks without your doctor's advice.")
        if fat_high:
            comp_tips.append("Keep your remaining meals lighter (steamed, grilled, or dal-based) and add soluble fibre like oats or vegetables.")
        if has_nutrition and energy_kcal > 400:
            comp_tips.append("Weigh the portion instead of eating straight from the pack, and add 20–30 minutes of light movement today.")
        if not comp_tips:
            comp_tips.append("Stay hydrated with water and balance the rest of the day with whole vegetables, protein, and fibre.")

    swaps = _pick_safe_swaps(
        product_category=product_category,
        sugar_high=sugar_high,
        salt_high=salt_high,
        conditions=conditions,
        diet_prefs=diet_prefs,
        limit=3,
    )

    alt_tip = (
        f"Try swapping with {swaps[0].name}."
        if swaps and verdict != "Safe"
        else "Pair with fresh fruit, vegetables, or water for balanced nutrition."
    )

    return CustomHealthReportOut(
        verdict=verdict,
        headline=headline,
        safe_serving_advice=safe_advice,
        safe_serving_grams=safe_grams,
        portion_equivalent=_format_portion_equivalent(safe_grams, serving_size),
        can_compensate=can_compensate,
        compensation_tips=comp_tips[:4],
        recommended_swaps=swaps,
        is_personalized=is_personalized,
        bmi=bmi,
        condition_impacts=impacts,
        gym_fitness_fit=gym_fit,
        better_alternative_tip=alt_tip,
        source="deterministic",
    )


def generate_custom_health_report(
    user: User | None,
    product_name: str,
    ingredients: list[str],
    score_result: dict[str, Any],
    allergens: list[AllergenHit],
    profile_override: dict[str, Any] | None = None,
    use_ai: bool = True,
    use_personalized: bool = True,
    serving_size: str = "100g",
) -> CustomHealthReportOut:
    """
    Generate either a personalized health/fitness report (when use_personalized=True)
    or a normal general report (when use_personalized=False), optionally enriched by Gemini.
    """
    profile = _profile_from_source(user, profile_override, use_personalized=use_personalized)
    baseline = _deterministic_health_report(
        profile, product_name, ingredients, score_result, allergens, serving_size=serving_size
    )
    if not use_ai:
        return baseline

    settings = get_settings()
    if not settings.gemini_api_key:
        return baseline

    try:
        from google import genai

        client = genai.Client(api_key=settings.gemini_api_key)
        product_summary = {
            "product_name": product_name,
            "serving_size": serving_size,
            "nutri_score_grade": score_result.get("score_grade"),
            "score_numeric": score_result.get("score_numeric"),
            "per_100g": score_result.get("per_100g"),
            "ingredients": ingredients[:40],
            "allergens": [{"allergen": a.allergen, "severity": getattr(a, "severity", "contains")} for a in allergens],
            "deterministic_baseline": baseline.model_dump(exclude={"recommended_swaps"}),
        }
        mode_instruction = (
            f"User Profile: {json.dumps({**profile, 'bmi': baseline.bmi})}\n"
            if use_personalized
            else "Mode: GENERAL REPORT (do NOT reference any user medical conditions or personal profile).\n"
        )
        prompt = (
            "You are a clinical nutrition advisor. Generate a clear, practical food report.\n"
            "Rules:\n"
            "- Never override a deterministic 'Avoid' verdict when an allergen/dietary/celiac/lactose/custom-avoid conflict exists.\n"
            "- If can_compensate is false (hard allergen/celiac), compensation_tips MUST only warn not to eat it and never suggest compensating.\n"
            "- If nutrition values are null/missing, explicitly evaluate ingredients—do NOT claim 0g sugar or 0 kcal.\n"
            "- Keep each field concise, specific to this product, and plain-language.\n\n"
            f"{mode_instruction}"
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

            final_comp = (
                baseline.compensation_tips
                if not baseline.can_compensate
                else (parsed.compensation_tips[:4] or baseline.compensation_tips)
            )
            return CustomHealthReportOut(
                verdict=final_verdict,
                headline=parsed.headline,
                safe_serving_advice=parsed.safe_serving_advice,
                safe_serving_grams=baseline.safe_serving_grams,
                portion_equivalent=baseline.portion_equivalent,
                can_compensate=baseline.can_compensate,
                compensation_tips=final_comp,
                recommended_swaps=baseline.recommended_swaps,
                is_personalized=baseline.is_personalized,
                bmi=baseline.bmi,
                condition_impacts=parsed.condition_impacts[:5] or baseline.condition_impacts,
                gym_fitness_fit=parsed.gym_fitness_fit,
                better_alternative_tip=parsed.better_alternative_tip,
                source="gemini_3.5_flash_lite",
            )
    except Exception as exc:
        logger.warning("Gemini health report failed, using deterministic fallback: %s", exc)

    return baseline


def answer_product_question(
    user: User,
    question: str,
    product_name: str,
    ingredients: list[str],
    score_breakdown: dict[str, Any],
    allergens: list[dict[str, Any]],
    health_report: dict[str, Any],
) -> dict[str, str]:
    """Answer a user's question about a specific scanned product grounded in its data & profile."""
    use_personalized = bool(health_report.get("is_personalized", True))
    profile = _profile_from_source(user, use_personalized=use_personalized)
    context = {
        "product_name": product_name,
        "nutri_score_grade": score_breakdown.get("score_grade"),
        "score_numeric": score_breakdown.get("score_numeric"),
        "per_100g": score_breakdown.get("per_100g"),
        "ingredients": ingredients[:40],
        "allergens": allergens,
        "health_report": {k: v for k, v in health_report.items() if k != "recommended_swaps"},
        "user_profile": profile,
    }
    prompt = (
        "You are LabelLens Nutrition Assistant. Answer the user's question concisely (3-5 sentences max), "
        "strictly grounded in the product data below. Never invent missing nutrition numbers. "
        "If an allergen or medical condition conflict exists, state it clearly first.\n\n"
        f"Context: {json.dumps(context)}\n"
        f"User question: {question.strip()}"
    )

    settings = get_settings()
    if settings.gemini_api_key:
        try:
            from google import genai

            client = genai.Client(api_key=settings.gemini_api_key)
            resp = client.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt)
            text = (resp.text or "").strip()
            if text:
                return {"answer": text, "source": "gemini_3.5_flash_lite"}
        except Exception as exc:
            logger.warning("Gemini Q&A failed: %s", exc)

    if settings.groq_api_key:
        try:
            from groq import Groq

            client = Groq(api_key=settings.groq_api_key)
            resp = client.chat.completions.create(
                model="openai/gpt-oss-20b",
                temperature=0.2,
                messages=[{"role": "user", "content": prompt}],
            )
            text = (resp.choices[0].message.content or "").strip()
            if text:
                return {"answer": text, "source": "groq_ai"}
        except Exception as exc:
            logger.warning("Groq Q&A failed: %s", exc)

    per_100g = score_breakdown.get("per_100g") or {}
    verdict = health_report.get("verdict") or "Limit"
    headline = health_report.get("headline") or f"{product_name} is rated {verdict}."
    parts = [headline]
    if health_report.get("safe_serving_advice"):
        parts.append(health_report["safe_serving_advice"])
    if per_100g.get("sugars_g") is not None or per_100g.get("protein_g") is not None:
        parts.append(
            f"Per 100g: sugars {per_100g.get('sugars_g', 'N/A')}g, protein {per_100g.get('protein_g', 'N/A')}g, "
            f"salt {per_100g.get('salt_g', 'N/A')}g."
        )
    if allergens:
        parts.append("Flagged allergens: " + ", ".join(a.get("allergen", "") for a in allergens) + ".")
    return {"answer": " ".join(parts), "source": "deterministic"}
