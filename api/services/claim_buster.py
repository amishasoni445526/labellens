"""Deterministic Front-of-Pack Claim Buster that fact-checks marketing claims against actual label data."""

from typing import Any
from api.services.allergens import SUGAR_ALIASES, word_match_terms


def check_front_of_pack_claims(
    claims: list[str],
    ingredients: list[str],
    score_breakdown: dict[str, Any],
    raw_text: str = "",
) -> list[dict[str, str]]:
    """Verify common packaging claims against per-100g nutrition & actual ingredients."""
    per_100g = score_breakdown.get("per_100g") or {}
    ing_list = [i.strip() for i in ingredients if i and i.strip()]
    ing_text = " | ".join(ing_list).lower()
    sugars = per_100g.get("sugars_g")
    sat_fat = per_100g.get("saturated_fat_g")
    trans_fat = per_100g.get("trans_fat_g")
    salt = per_100g.get("salt_g")
    sodium_mg = salt * 400.0 if salt is not None else None
    protein = per_100g.get("protein_g")
    fibre = per_100g.get("fibre_g")
    energy_kcal = (per_100g["energy_kj"] / 4.184) if per_100g.get("energy_kj") is not None else None

    results: list[dict[str, str]] = []
    for raw_claim in claims[:10]:
        c = raw_claim.strip()
        cl = c.lower()
        if not c:
            continue

        if "no added sugar" in cl or "sugar free" in cl or "zero sugar" in cl:
            hidden = word_match_terms(ing_text, SUGAR_ALIASES)
            if "zero sugar" in cl or "sugar free" in cl:
                if sugars is not None and sugars > 0.5:
                    results.append({"claim": c, "status": "misleading", "summary": f"Contains {sugars:.1f}g sugar per 100g (above 0.5g sugar-free cutoff)."})
                elif hidden:
                    results.append({"claim": c, "status": "caution", "summary": f"Lists sweetening/glycemic ingredient(s): {', '.join(hidden[:3])}."})
                else:
                    results.append({"claim": c, "status": "verified", "summary": "Low/zero sugar with no obvious sugar aliases listed."})
            else:
                if hidden:
                    results.append({"claim": c, "status": "misleading", "summary": f"Ingredient list contains sugar/syrup alias(es): {', '.join(hidden[:4])}."})
                elif sugars is not None and sugars > 5.0:
                    results.append({"claim": c, "status": "caution", "summary": f"Contains {sugars:.1f}g natural/total sugars per 100g — still impacts blood glucose."})
                else:
                    results.append({"claim": c, "status": "verified", "summary": "No common added sugar terms detected."})
            continue

        if "high protein" in cl or "protein rich" in cl:
            if protein is None:
                results.append({"claim": c, "status": "caution", "summary": "Protein value missing — cannot verify claim."})
            elif protein >= 12.0:
                pct_cal = ((protein * 4) / energy_kcal * 100) if (energy_kcal and energy_kcal > 0) else 0
                if energy_kcal and pct_cal < 15:
                    results.append({"claim": c, "status": "caution", "summary": f"{protein:.1f}g protein/100g, but only ~{round(pct_cal)}% of calories come from protein."})
                else:
                    results.append({"claim": c, "status": "verified", "summary": f"Strong protein density: {protein:.1f}g per 100g."})
            else:
                results.append({"claim": c, "status": "misleading", "summary": f"Only {protein:.1f}g protein per 100g (below typical 12g+ high-protein mark)."})
            continue

        if "multigrain" in cl or "whole grain" in cl or "whole wheat" in cl:
            top_ing = (ing_list[0] if ing_list else "").lower()
            refined_first = bool(word_match_terms(top_ing, ("maida", "refined wheat", "refined flour", "sugar")))
            if refined_first:
                results.append({"claim": c, "status": "misleading", "summary": f"Main ingredient (#1 by weight) is refined: '{ing_list[0]}'."})
            elif word_match_terms(ing_text, ("whole wheat", "oats", "ragi", "bajra", "jowar", "whole grain", "barley")):
                results.append({"claim": c, "status": "verified", "summary": "Whole grains appear without refined maida leading the list."})
            else:
                results.append({"claim": c, "status": "caution", "summary": "Check the exact % of whole grains vs refined flour on the pack."})
            continue

        if "zero trans fat" in cl or "trans fat free" in cl:
            hydro = word_match_terms(ing_text, ("partially hydrogenated", "hydrogenated", "vanaspati", "shortening"))
            if hydro:
                results.append({"claim": c, "status": "misleading", "summary": f"Lists {', '.join(hydro[:2])}, which can contain trace hidden trans fats (<0.2–0.5g rounding rule)."})
            elif trans_fat is not None and trans_fat > 0.2:
                results.append({"claim": c, "status": "caution", "summary": f"Lists {trans_fat:.2f}g trans fat per 100g."})
            else:
                results.append({"claim": c, "status": "verified", "summary": "No hydrogenated fats or elevated trans fat detected."})
            continue

        if "baked" in cl or "not fried" in cl or "healthy" in cl or "natural" in cl:
            oils = word_match_terms(ing_text, ("palm oil", "palmolein", "hydrogenated", "vegetable oil"))
            if "natural" in cl and word_match_terms(ing_text + " " + raw_text.lower(), ("artificial", "synthetic", "e102", "e110", "e129", "e951", "e955", "e319")):
                results.append({"claim": c, "status": "misleading", "summary": "Contains synthetic additives/sweeteners/dyes despite 'natural' wording."})
            elif sat_fat is not None and sat_fat > 6.0:
                results.append({"claim": c, "status": "caution", "summary": f"Still high in saturated fat ({sat_fat:.1f}g/100g) even if baked."})
            elif oils and "palm" in " ".join(oils):
                results.append({"claim": c, "status": "caution", "summary": f"Contains {', '.join(oils[:2])}; check total fat & calories."})
            else:
                results.append({"claim": c, "status": "verified", "summary": "No major red flags found against this claim."})
            continue

        if "low sodium" in cl or "low salt" in cl:
            if sodium_mg is None:
                results.append({"claim": c, "status": "caution", "summary": "Sodium value missing — cannot verify."})
            elif sodium_mg <= 120:
                results.append({"claim": c, "status": "verified", "summary": f"Low sodium: {round(sodium_mg)}mg per 100g."})
            else:
                results.append({"claim": c, "status": "misleading", "summary": f"Contains {round(sodium_mg)}mg sodium/100g (above typical 120mg low-sodium threshold)."})
            continue

        if "high fibre" in cl or "high fiber" in cl or "fibre rich" in cl:
            if fibre is None:
                results.append({"claim": c, "status": "caution", "summary": "Fibre value missing — cannot verify."})
            elif fibre >= 6.0:
                results.append({"claim": c, "status": "verified", "summary": f"High fibre: {fibre:.1f}g per 100g."})
            else:
                results.append({"claim": c, "status": "misleading", "summary": f"Only {fibre:.1f}g fibre per 100g (below typical 6g/100g high-fibre bar)."})
            continue

        results.append({"claim": c, "status": "caution", "summary": "Claim requires manual pack verification against nutrition facts."})

    return results
