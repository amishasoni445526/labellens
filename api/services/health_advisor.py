"""Hybrid personalized health & fitness advisor (deterministic clinical rules for 35+ conditions
+ Gemini AI with timeout & language support), compensation steps, allergy-safe swap links, and Q&A."""

import json
import logging
import re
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
    condition_impacts: list[str] = Field(description="2-5 bullet points explaining impact on user's medical conditions or general health.")
    compensation_tips: list[str] = Field(description="2-4 practical steps to balance/compensate if eaten (never suggest compensating for an allergen/celiac trigger).")
    gym_fitness_fit: str = Field(description="How this fits the user's fitness goal, age, activity level, or general nutrition balance.")
    better_alternative_tip: str = Field(description="One actionable swap or pairing tip.")


def build_shopping_links(query: str) -> dict[str, str]:
    """Generate clean search URLs for Indian e-commerce & quick-commerce apps."""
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


_SWAP_CATALOG: list[dict[str, Any]] = [
    {
        "name": "Roasted Makhana (Fox Nuts)",
        "reason": "Light, crunchy, low-GI snack with far less saturated fat and sugar.",
        "search_query": "roasted makhana plain salted",
        "categories": {"snack", "sweet", "general", "salty"},
        "tags": {"gluten_free", "dairy_free", "nut_free", "soy_free", "egg_free", "vegan", "vegetarian", "jain", "low_purine"},
    },
    {
        "name": "Roasted Chickpeas (Bhuna Chana)",
        "reason": "High plant protein and fibre to blunt blood sugar spikes and keep you full.",
        "search_query": "roasted chana unsalted",
        "categories": {"snack", "salty", "general", "protein"},
        "tags": {"gluten_free", "dairy_free", "nut_free", "soy_free", "egg_free", "vegan", "vegetarian", "jain"},
    },
    {
        "name": "Plain Unsweetened Greek Yogurt",
        "reason": "High protein and low sugar — ideal swap for creamy or sweet snacks.",
        "search_query": "unsweetened greek yogurt plain",
        "categories": {"sweet", "snack", "protein", "general"},
        "tags": {"gluten_free", "nut_free", "soy_free", "egg_free", "vegetarian", "jain", "low_purine"},
    },
    {
        "name": "Whole Grain Rolled Oats",
        "reason": "Rich in beta-glucan soluble fibre that supports cholesterol and steady energy.",
        "search_query": "rolled oats plain unsweetened",
        "categories": {"sweet", "snack", "general", "breakfast"},
        "tags": {"dairy_free", "nut_free", "soy_free", "egg_free", "vegan", "vegetarian", "jain", "low_purine"},
    },
    {
        "name": "Roasted Almonds & Walnuts (Unsalted)",
        "reason": "Healthy fats and protein with virtually zero sugar — great for PCOD/Diabetes.",
        "search_query": "unsalted roasted almonds walnuts",
        "categories": {"sweet", "snack", "general", "protein"},
        "tags": {"gluten_free", "dairy_free", "soy_free", "egg_free", "vegan", "vegetarian", "jain", "contains_nuts", "low_purine"},
    },
    {
        "name": "Unsweetened Sparkling Water with Lime",
        "reason": "Zero sugar, zero calories alternative to sodas and sweetened juices.",
        "search_query": "unsweetened sparkling water lime",
        "categories": {"beverage", "sweet"},
        "tags": {"gluten_free", "dairy_free", "nut_free", "soy_free", "egg_free", "vegan", "vegetarian", "jain", "low_purine"},
    },
    {
        "name": "Plain Coconut Water (No Added Sugar)",
        "reason": "Refreshing light drink without refined sugars or artificial colours.",
        "search_query": "unsweetened coconut water",
        "categories": {"beverage"},
        "tags": {"gluten_free", "dairy_free", "nut_free", "soy_free", "egg_free", "vegan", "vegetarian", "jain", "kidney_avoid_potassium", "low_purine"},
    },
    {
        "name": "Roasted Pumpkin & Sunflower Seeds",
        "reason": "Nut-free, dairy-free crunch rich in magnesium, fibre, and healthy fats.",
        "search_query": "roasted pumpkin sunflower seeds unsalted",
        "categories": {"snack", "salty", "general", "protein"},
        "tags": {"gluten_free", "dairy_free", "nut_free", "soy_free", "egg_free", "vegan", "vegetarian", "jain", "low_purine"},
    },
    {
        "name": "Dark Chocolate (70%+ Cocoa, Low Sugar)",
        "reason": "Satisfies chocolate cravings with much less sugar and palm oil.",
        "search_query": "70 percent dark chocolate bar",
        "categories": {"sweet"},
        "tags": {"gluten_free", "nut_free", "soy_free", "egg_free", "vegetarian", "jain", "dairy_free", "contains_caffeine"},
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
    is_lactose = any("lactose" in c or "milk protein" in c or "dairy" in c for c in conditions)
    is_nut_allergy = any("nut" in c or "peanut" in c for c in conditions)
    is_kidney = any("kidney" in c or "ckd" in c for c in conditions)
    is_pregnancy_or_child = any("pregnan" in c or "child" in c or "toddler" in c for c in conditions)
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
        if is_pregnancy_or_child and "contains_caffeine" in tags:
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
            "age": None,
            "weight_kg": None,
            "height_cm": None,
            "target_weight_kg": None,
            "activity_level": "lightly_active",
            "fitness_goal": "general_wellness",
            "stress_level": "moderate",
            "sleep_hours": None,
            "medications": "",
            "preferred_language": "en",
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
            "age": profile_override.get("age"),
            "weight_kg": profile_override.get("weight_kg"),
            "height_cm": profile_override.get("height_cm"),
            "target_weight_kg": profile_override.get("target_weight_kg"),
            "activity_level": profile_override.get("activity_level") or "lightly_active",
            "fitness_goal": profile_override.get("fitness_goal") or "general_wellness",
            "stress_level": profile_override.get("stress_level") or "moderate",
            "sleep_hours": profile_override.get("sleep_hours"),
            "medications": profile_override.get("medications") or "",
            "preferred_language": profile_override.get("preferred_language") or "en",
            "medical_conditions": list(profile_override.get("medical_conditions") or []),
            "dietary_preferences": list(profile_override.get("dietary_preferences") or []),
            "custom_avoid_ingredients": list(profile_override.get("custom_avoid_ingredients") or []),
            "custom_health_notes": profile_override.get("custom_health_notes") or "",
            "is_personalized": True,
        }
    if user is None:
        return _profile_from_source(None, use_personalized=False)
    return {
        "label": user.username or "You",
        "gender": user.gender,
        "age": getattr(user, "age", None),
        "weight_kg": user.weight_kg,
        "height_cm": user.height_cm,
        "target_weight_kg": getattr(user, "target_weight_kg", None),
        "activity_level": getattr(user, "activity_level", "lightly_active") or "lightly_active",
        "fitness_goal": user.fitness_goal,
        "stress_level": getattr(user, "stress_level", "moderate") or "moderate",
        "sleep_hours": getattr(user, "sleep_hours", None),
        "medications": getattr(user, "medications", "") or "",
        "preferred_language": getattr(user, "preferred_language", "en") or "en",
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
    """Compute a deterministic clinical-rule report covering 35+ medical conditions,
    medications, allergies, dietary prefs, safe-serving cap, compensation, and safe swaps."""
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
    meds_text = (profile.get("medications") or "").lower()
    goal = (profile["fitness_goal"] or "general_wellness").lower()
    age = profile.get("age")
    bmi = _compute_bmi(profile["weight_kg"], profile["height_cm"])
    is_personalized = bool(profile.get("is_personalized", True))

    refined_carbs = word_match_terms(
        ing_text,
        ("maida", "refined wheat", "rice meal", "rice flour", "corn meal", "corn flour", "maltodextrin", "starch"),
    )
    added_sugars = word_match_terms(
        ing_text,
        ("sugar", "sucrose", "fructose", "glucose syrup", "corn syrup", "dextrose", "jaggery", "invert syrup", "hfcs", "liquid glucose", "honey"),
    )
    heavy_fats = word_match_terms(
        ing_text,
        ("palm oil", "palmolein", "hydrogenated", "vanaspati", "vegetable oil", "shortening", "butter", "ghee", "coconut oil", "palm kernel"),
    )
    salt_terms = word_match_terms(ing_text, ("salt", "iodised salt", "black salt", "sodium", "msg", "e621"))
    whole_foods = word_match_terms(
        ing_text,
        ("oats", "whole grain", "whole wheat", "ragi", "bajra", "jowar", "almond", "walnut", "peanut", "chia", "flax", "whey", "lentil", "chickpea", "gram flour"),
    )
    purine_terms = word_match_terms(ing_text, ("e627", "e631", "e635", "yeast extract", "meat", "anchovy", "sardine", "hfcs", "high fructose corn syrup", "fructose"))
    acid_gerd_terms = word_match_terms(ing_text, ("caffeine", "chilli", "chili", "pepper", "citric acid", "e330", "phosphoric acid", "e338", "mint", "peppermint", "cocoa", "chocolate", "vinegar", "garlic", "onion", "tomato"))
    fodmap_terms = word_match_terms(ing_text, ("sorbitol", "e420", "mannitol", "e421", "maltitol", "e965", "xylitol", "e967", "inulin", "chicory", "garlic", "onion", "lactose", "hfcs", "carrageenan", "e407", "e466"))
    artificial_sweeteners = word_match_terms(ing_text, ("aspartame", "e951", "saccharin", "e954", "cyclamate", "e952", "acesulfame", "e950", "sucralose", "e955"))
    caffeine_terms = word_match_terms(ing_text, ("caffeine", "taurine", "guarana", "coffee extract", "energy blend"))
    phosphate_terms = word_match_terms(ing_text, ("phosphoric acid", "e338", "e339", "e341", "e450", "e451", "e452", "phosphate"))
    synthetic_dyes = word_match_terms(ing_text, ARTIFICIAL_COLOUR_TERMS)
    migraine_triggers = word_match_terms(ing_text, ("msg", "e621", "e627", "e631", "e635", "aspartame", "e951", "tyramine", "nitrite", "e250", "caffeine", "sulphite", "e220", "e223"))
    histamine_terms = word_match_terms(ing_text, ("vinegar", "e260", "yeast", "yeast extract", "e211", "sodium benzoate", "sulphite", "e220", "e223", "e224", "fermented", "soy sauce", "cheese", "cocoa"))

    hard_avoid = False
    allergen_hard_stop = False
    limit_triggers = 0
    impacts: list[str] = []
    safe_grams: int | None = None

    sugar_high = (has_nutrition and sugars > 10.0) or bool(added_sugars) or bool(refined_carbs)
    salt_high = (has_nutrition and sodium_mg > 450) or bool(salt_terms and not has_nutrition)
    fat_high = (has_nutrition and (sat_fat > 5.0 or trans_fat > 0.5)) or bool(heavy_fats and not has_nutrition)
    has_kidney = any("kidney" in c or "ckd" in c for c in conditions)

    def cap_grams(g: int) -> None:
        nonlocal safe_grams
        safe_grams = g if safe_grams is None else min(safe_grams, g)

    # 1. Hard Allergies & Intolerances
    allergen_rules = [
        (("celiac", "gluten"), ("gluten", "wheat"), ("maida", "wheat", "gluten", "barley", "rye"), "Celiac / Gluten Intolerance", True),
        (("lactose", "dairy", "milk protein"), ("milk",), ("milk", "whey", "lactose", "casein", "butter"), "Dairy / Lactose", True),
        (("nut", "peanut"), ("nut", "peanut"), ("peanut", "groundnut", "almond", "cashew", "walnut", "hazelnut", "pistachio"), "Nut / Peanut Allergy", True),
        (("soy allergy",), ("soy",), ("soy", "soya", "soybean", "tofu"), "Soy Allergy", True),
        (("egg allergy",), ("egg",), EGG_TERMS, "Egg Allergy", True),
        (("shellfish", "fish allergy"), ("fish", "shellfish"), ("fish", "shrimp", "prawn", "crab", "lobster", "anchovy"), "Fish / Shellfish Allergy", True),
        (("sesame allergy",), ("sesame",), ("sesame", "tahini", "gingelly"), "Sesame Allergy", True),
        (("sulphite", "sulfite"), ("sulphite", "sulfite"), ("e220", "e221", "e222", "e223", "e224", "metabisulphite", "metabisulfite"), "Sulphite Sensitivity", True),
    ]
    for cond_keys, alg_keys, ing_keys, label, trace_avoid in allergen_rules:
        if any(any(ck in c for ck in cond_keys) for c in conditions):
            if any(any(ak in a for ak in alg_keys) for a in contains_allergens) or word_match_terms(ing_text, ing_keys):
                hard_avoid = True
                allergen_hard_stop = True
                cap_grams(0)
                impacts.append(f"AVOID ({label}): Contains triggering ingredients.")
            elif any(any(ak in a for ak in alg_keys) for a in trace_allergens):
                if trace_avoid and ("allergy" in label.lower()):
                    hard_avoid = True
                    allergen_hard_stop = True
                    cap_grams(0)
                    impacts.append(f"AVOID ({label}): Label warns of possible traces (shared equipment).")
                else:
                    limit_triggers += 1
                    impacts.append(f"CAUTION ({label}): May contain traces.")

    if any("msg" in c for c in conditions) and word_match_terms(ing_text, ("msg", "e621", "monosodium glutamate", "e627", "e631", "e635", "yeast extract")):
        hard_avoid = True
        cap_grams(0)
        impacts.append("AVOID (MSG Sensitivity): Contains MSG or glutamate flavor enhancers.")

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

    if "no_artificial_colours" in diet_prefs and synthetic_dyes:
        limit_triggers += 1
        impacts.append(f"Flag (Artificial Colours): Contains {', '.join(synthetic_dyes[:3])}.")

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

    # 2. Metabolic & Hormonal (PCOD/PCOS, Diabetes, Insulin Resistance, Metabolic Syndrome, Obesity)
    metabolic = any(k in c for c in conditions for k in ("pcod", "pcos", "diabet", "insulin resistance", "metabolic syndrome", "obesity", "acne"))
    if metabolic:
        cond_label = "PCOD/PCOS" if any("pcod" in c or "pcos" in c for c in conditions) else ("Diabetes / Insulin" if any("diabet" in c or "insulin" in c for c in conditions) else "Metabolic / Skin")
        if has_nutrition:
            if (per_100g.get("sugars_g") is not None and sugars > 15.0) or trans_fat > 0.5:
                hard_avoid = True
                cap_grams(0)
                impacts.append(f"Avoid for {cond_label}: High sugar ({sugars:.1f}g/100g) or trans fat ({trans_fat:.1f}g/100g) spikes insulin.")
            elif (per_100g.get("sugars_g") is not None and sugars > 6.0) or refined_carbs or added_sugars:
                limit_triggers += 1
                calc_g = max(15, min(35, int((12.0 / max(sugars, 4.0)) * 100))) if sugars > 0 else 25
                cap_grams(calc_g)
                triggers = ", ".join(list(dict.fromkeys(refined_carbs[:3] + added_sugars[:2]))) or f"{sugars:.1f}g sugar/100g"
                impacts.append(f"Limit for {cond_label}: Contains glycemic triggers ({triggers}). Keep portion <= {calc_g}g.")
            else:
                impacts.append(f"Insulin-friendly ({cond_label}): Low sugars ({sugars:.1f}g/100g) and {fibre:.1f}g/100g fibre.")
        elif refined_carbs or added_sugars:
            limit_triggers += 1
            cap_grams(25)
            found = ", ".join(dict.fromkeys(refined_carbs[:3] + added_sugars[:2]))
            impacts.append(f"Limit for {cond_label}: Contains refined/glycemic carbs ({found}) even without a nutrition table.")

    # 3. Heart, Blood Pressure & Lipids
    if any(k in c for c in conditions for k in ("hypertension", "high bp", "kidney", "heart disease", "coronary")):
        if has_nutrition and per_100g.get("salt_g") is not None:
            if sodium_mg > 500 or salt > 1.25:
                limit_triggers += 1
                calc_g = max(15, min(30, int((250.0 / max(sodium_mg, 1.0)) * 100)))
                cap_grams(calc_g)
                impacts.append(f"High Sodium Alert ({round(sodium_mg)}mg/100g): Strains blood pressure/kidneys. Keep under {calc_g}g.")
            else:
                impacts.append(f"Sodium is moderate/low ({round(sodium_mg)}mg/100g).")
        elif salt_terms:
            limit_triggers += 1
            cap_grams(25)
            impacts.append(f"Watch sodium: Contains {', '.join(salt_terms[:3])}. Scan nutrition table for exact mg.")

    if has_kidney and phosphate_terms:
        limit_triggers += 1
        impacts.append(f"Kidney Care phosphate alert: Contains added phosphate ({', '.join(phosphate_terms[:3])}).")

    if any("kidney stone" in c for c in conditions) and (salt_high or word_match_terms(ing_text, ("oxalate", "spinach", "cocoa", "chocolate", "almond", "peanut", "cashew"))):
        limit_triggers += 1
        impacts.append("Kidney Stones note: High sodium or oxalate-rich ingredients noted — drink plenty of water.")

    if any(k in c for c in conditions for k in ("cholesterol", "heart", "fatty liver", "triglycerid", "gallbladder")):
        if (has_nutrition and ((per_100g.get("saturated_fat_g") is not None and sat_fat > 5.0) or trans_fat > 0.5)) or heavy_fats:
            limit_triggers += 1
            cap_grams(25)
            fat_note = f"{sat_fat:.1f}g/100g sat fat" if (has_nutrition and per_100g.get("saturated_fat_g") is not None) else ", ".join(heavy_fats[:2])
            impacts.append(f"Limit for Heart/Liver/Gallbladder: {fat_note} can worsen LDL, triglycerides, or liver/gallbladder load.")

    if any("triglycerid" in c for c in conditions) and sugar_high:
        limit_triggers += 1
        impacts.append("High Triglycerides note: Added sugars and refined carbs directly raise blood triglycerides.")

    if any("low blood pressure" in c for c in conditions) and has_nutrition and salt_high is False:
        impacts.append("Low BP note: Stay hydrated; moderate electrolytes with regular meals as advised.")

    if any("anemia" in c or "low iron" in c for c in conditions):
        if word_match_terms(ing_text, ("iron", "ragi", "bajra", "lentil", "chickpea", "vitamin c", "ascorbic")):
            impacts.append("Anemia supportive: Contains iron or vitamin C-related ingredients that aid absorption.")
        elif word_match_terms(ing_text, ("tea", "coffee", "caffeine", "tannin")):
            impacts.append("Anemia note: Tea/coffee tannins can reduce iron absorption — separate from iron-rich meals.")

    # 4. Thyroid & Medications
    if any("thyroid" in c for c in conditions) or "levothyroxine" in meds_text or "thyroid" in meds_text:
        if word_match_terms(ing_text, ("soy", "soya", "soybean", "soy lecithin", "soy protein")):
            limit_triggers += 1
            impacts.append("Thyroid / Levothyroxine note: Contains soy — keep 3–4 hours away from thyroid medication.")
        if any("hyperthyroid" in c for c in conditions) and caffeine_terms:
            limit_triggers += 1
            impacts.append("Hyperthyroidism alert: Contains caffeine/stimulants which can worsen palpitations.")

    if any(m in meds_text for m in ("warfarin", "blood thinner", "coumadin")) and word_match_terms(ing_text, ("vitamin k", "spinach", "kale", "green tea")):
        impacts.append("Medication note (Blood thinners): Keep vitamin K-rich ingredients consistent with doctor guidance.")

    if "metformin" in meds_text and sugar_high:
        impacts.append("Medication note (Metformin): Pairing high-sugar foods with protein/fibre helps steady glucose swings.")

    # 5. Digestive, Gut & Gout
    if any(k in c for c in conditions for k in ("gerd", "reflux", "gastritis", "ulcer")) and acid_gerd_terms:
        limit_triggers += 1
        impacts.append(f"Reflux / Gastritis trigger: Contains {', '.join(acid_gerd_terms[:3])}.")

    if any("ibs" in c or "sensitive gut" in c for c in conditions) and fodmap_terms:
        limit_triggers += 1
        impacts.append(f"IBS / Gut sensitivity alert: Contains potential FODMAP/irritant ({', '.join(fodmap_terms[:3])}).")

    if any("constipat" in c for c in conditions) and has_nutrition and per_100g.get("fibre_g") is not None:
        if fibre < 3.0:
            impacts.append(f"Constipation note: Low fibre ({fibre:.1f}g/100g) — pair with fruit, oats, or vegetables.")
        else:
            impacts.append(f"Helpful for digestion: Good fibre ({fibre:.1f}g/100g) — drink plenty of water.")

    if any(k in c for c in conditions for k in ("gout", "uric acid")) and purine_terms:
        limit_triggers += 1
        cap_grams(25)
        impacts.append(f"Gout / Uric Acid alert: Contains purine or fructose trigger ({', '.join(purine_terms[:3])}).")

    if any("migraine" in c for c in conditions) and migraine_triggers:
        limit_triggers += 1
        impacts.append(f"Migraine trigger check: Contains {', '.join(migraine_triggers[:3])}.")

    if any("histamine" in c for c in conditions) and histamine_terms:
        limit_triggers += 1
        impacts.append(f"Histamine check: Contains {', '.join(histamine_terms[:3])}.")

    # 6. Life Stage (Pregnancy, Breastfeeding, Child, Senior)
    is_pregnancy = any("pregnan" in c for c in conditions)
    is_child = any("child" in c or "toddler" in c for c in conditions) or (age is not None and age < 13)
    if is_pregnancy or any("breastfeed" in c for c in conditions):
        if caffeine_terms:
            limit_triggers += 1
            impacts.append(f"Pregnancy/Nursing alert: Contains {', '.join(caffeine_terms[:2])} — limit caffeine intake.")
        if artificial_sweeteners:
            limit_triggers += 1
            impacts.append(f"Pregnancy/Nursing note: Contains artificial sweetener ({', '.join(artificial_sweeteners[:2])}).")
        if word_match_terms(ing_text, ("unpasteurized", "raw milk", "alcohol", "wine", "rum")):
            hard_avoid = True
            cap_grams(0)
            impacts.append("AVOID (Pregnancy/Nursing): Contains unsafe unpasteurized or alcohol-derived ingredient.")

    if is_child:
        if synthetic_dyes:
            limit_triggers += 1
            impacts.append(f"Kids Alert: Contains synthetic dye(s) ({', '.join(synthetic_dyes[:3])}) linked to sensitivity in children.")
        if caffeine_terms:
            hard_avoid = True
            cap_grams(0)
            impacts.append(f"AVOID for Kids: Contains caffeine/stimulants ({', '.join(caffeine_terms[:2])}).")
        if has_nutrition and sugars > 12.0:
            limit_triggers += 1
            cap_grams(20)
            impacts.append(f"Kids Sugar Alert ({sugars:.1f}g/100g): High for children — keep portion <= 20g.")

    if any("senior" in c for c in conditions) or (age is not None and age >= 60):
        if salt_high:
            limit_triggers += 1
            impacts.append("Senior Care note: Keep sodium modest to protect heart and kidneys.")

    # 7. Fitness Goal / General summary
    if not is_personalized:
        if has_nutrition:
            gym_fit = f"General profile: {energy_kcal} kcal, {protein:.1f}g protein, {sugars:.1f}g sugars, and {fibre:.1f}g fibre per 100g."
        else:
            gym_fit = f"General ingredient view ({len(ingredients)} ingredients). Scan nutrition table for exact macros."
    elif "muscle" in goal or "gym" in goal:
        if has_nutrition and per_100g.get("protein_g") is not None:
            if protein >= 12.0:
                gym_fit = f"Strong muscle-gain fit: {protein:.1f}g protein per 100g ({energy_kcal} kcal/100g)."
            else:
                gym_fit = f"Low protein density for muscle gain ({protein:.1f}g protein vs {energy_kcal} kcal/100g). Pair with lean protein."
        else:
            gym_fit = "Scan the nutrition table to verify exact protein grams for muscle-building goals."
    elif "fat_loss" in goal or "loss" in goal:
        if has_nutrition and (energy_kcal > 400 or sugars > 10):
            limit_triggers += 1
            cap_grams(25)
            gym_fit = f"Calorie-dense for fat loss ({energy_kcal} kcal/100g). Weigh portions (<= {safe_grams}g)."
        else:
            gym_fit = f"Reasonable fit for fat loss ({energy_kcal} kcal/100g, {fibre:.1f}g fibre)." if has_nutrition else "Looks relatively light based on ingredients."
    elif "keto" in diet_prefs:
        if added_sugars or refined_carbs or (has_nutrition and sugars > 5.0):
            limit_triggers += 1
            cap_grams(20)
            gym_fit = "Not keto-friendly due to sugars or refined carbs."
        else:
            gym_fit = "Appears low-sugar based on available data; confirm total net carbs."
    else:
        if has_nutrition:
            gym_fit = f"Provides {energy_kcal} kcal, {protein:.1f}g protein, and {fibre:.1f}g fibre per 100g."
        else:
            gym_fit = f"Evaluated from {len(ingredients)} listed ingredients."

    # 8. General nutrition bullets when non-personalized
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

    # 9. Verdict
    grade = score_result.get("score_grade", "N/A")
    if hard_avoid:
        verdict = "Avoid"
        safe_grams = 0
        headline = f"Avoid {product_name} based on your health profile." if is_personalized else f"Limit {product_name} — poor general nutrition profile."
        safe_advice = (
            "0g recommended — avoid this product due to your allergy, celiac, or intolerance trigger."
            if allergen_hard_stop
            else "0g recommended — avoid this product due to your medical, dietary, or custom-avoid settings."
        )
    elif limit_triggers > 0 or (has_nutrition and grade in ("D", "E")):
        verdict = "Limit"
        safe_grams = safe_grams or 25
        headline = f"Consume {product_name} only in small portions (<= {safe_grams}g)." if is_personalized else f"Enjoy {product_name} occasionally in small portions (<= {safe_grams}g)."
        safe_advice = f"Safe occasional cap: up to {safe_grams}g per day, paired with fibre or protein."
    elif grade == "N/A" and not has_nutrition:
        verdict = "Limit"
        safe_grams = None
        headline = f"Nutrition table missing for {product_name} — check serving sizes carefully."
        safe_advice = "Scan or enter the nutrition facts table for exact calorie, sugar, and sodium limits."
    else:
        verdict = "Safe"
        safe_grams = None
        headline = f"{product_name} fits well with your health & fitness profile." if is_personalized else f"{product_name} has a generally balanced nutrition profile."
        safe_advice = "A standard serving size fits well in a balanced daily diet."

    if not impacts:
        if whole_foods:
            impacts.append(f"Key whole-food ingredients noted: {', '.join(whole_foods[:4])}. No condition conflicts flagged.")
        else:
            impacts.append("No specific condition conflicts flagged from the extracted nutrients/ingredients.")

    # 10. Compensation tips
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
    alt_tip = f"Try swapping with {swaps[0].name}." if swaps and verdict != "Safe" else "Pair with fresh fruit, vegetables, or water for balanced nutrition."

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
    """Generate personalized or general report, enriched by Gemini with timeout & language preference."""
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
        from google.genai import types as genai_types

        client = genai.Client(
            api_key=settings.gemini_api_key,
            http_options=genai_types.HttpOptions(timeout=12_000),
        )
        lang_map = {"en": "English", "hinglish": "Hinglish (simple Hindi in Latin script)", "hi": "simple Hindi (Devanagari)"}
        lang_label = lang_map.get(profile.get("preferred_language", "en"), "English")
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
            f"You are a clinical nutrition advisor. Reply in {lang_label}.\n"
            "Rules:\n"
            "- Never override a deterministic 'Avoid' verdict when an allergen/dietary/celiac/lactose/custom-avoid conflict exists.\n"
            "- If can_compensate is false, compensation_tips MUST only warn not to eat it.\n"
            "- If nutrition values are null/missing, evaluate ingredients—do NOT claim 0g sugar or 0 kcal.\n"
            "- Account for age, activity level, sleep/stress, medications, and every listed medical condition.\n\n"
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
    lang_map = {"en": "English", "hinglish": "Hinglish", "hi": "Hindi"}
    lang_label = lang_map.get(profile.get("preferred_language", "en"), "English")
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
        f"You are LabelLens Nutrition Assistant. Reply concisely in {lang_label} (3-5 sentences max), "
        "strictly grounded in the product data below. Never invent missing nutrition numbers. "
        "If an allergen or medical condition conflict exists, state it clearly first.\n\n"
        f"Context: {json.dumps(context)}\n"
        f"User question: {question.strip()}"
    )

    settings = get_settings()
    if settings.gemini_api_key:
        try:
            from google import genai
            from google.genai import types as genai_types

            client = genai.Client(
                api_key=settings.gemini_api_key,
                http_options=genai_types.HttpOptions(timeout=12_000),
            )
            resp = client.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt)
            text = (resp.text or "").strip()
            if text:
                return {"answer": text, "source": "gemini_3.5_flash_lite"}
        except Exception as exc:
            logger.warning("Gemini Q&A failed: %s", exc)

    if settings.groq_api_key:
        try:
            from groq import Groq

            client = Groq(api_key=settings.groq_api_key, timeout=12.0)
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
