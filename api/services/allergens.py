"""Deterministic keyword & synonym allergen detector with optional AI supplement."""

import re
from typing import Iterable

from api.schemas import AllergenHit

ALLERGEN_SYNONYMS: dict[str, list[str]] = {
    "Milk": [
        "milk", "milk solids", "skim milk", "whole milk", "buttermilk", "whey",
        "casein", "caseinate", "lactose", "butter", "ghee", "cream", "cheese",
        "yogurt", "curd", "milk fat", "milk protein",
    ],
    "Peanuts": [
        "peanut", "peanuts", "groundnut", "groundnuts", "arachis", "peanut butter",
        "peanut flour", "monkey nut",
    ],
    "Tree Nuts": [
        "almond", "almonds", "cashew", "cashews", "walnut", "walnuts", "hazelnut",
        "hazelnuts", "pistachio", "pistachios", "pecan", "pecans", "macadamia",
        "brazil nut", "pine nut", "marzipan", "praline", "tree nut", "tree nuts",
        "treenut", "treenuts",
    ],
    "Soy": [
        "soy", "soya", "soybean", "soybeans", "soy lecithin", "soya lecithin",
        "tofu", "edamame", "tempeh", "miso", "textured vegetable protein",
        "hydrolyzed soy protein",
    ],
    "Gluten / Wheat": [
        "wheat", "wheat flour", "refined wheat flour", "maida", "gluten", "barley",
        "rye", "malt", "spelt", "semolina", "durum", "couscous", "triticale",
        "oats", "oat flour",
    ],
    "Eggs": [
        "egg", "eggs", "egg white", "egg yolk", "egg powder", "albumin",
        "albumen", "ovalbumin", "lysozyme", "mayonnaise",
    ],
    "Fish": [
        "fish", "anchovy", "anchovies", "cod", "salmon", "tuna", "sardine",
        "fish oil", "fish sauce", "gelatin",
    ],
    "Shellfish": [
        "shrimp", "prawn", "prawns", "crab", "lobster", "crayfish", "krill",
        "crustacean", "shellfish", "mollusc", "mussel", "oyster", "squid",
    ],
    "Sesame": [
        "sesame", "sesame seed", "sesame seeds", "sesame oil", "tahini", "gingelly",
    ],
    "Mustard": [
        "mustard", "mustard seed", "mustard seeds", "mustard oil", "mustard flour",
    ],
    "Sulphites": [
        "sulphite", "sulfite", "sulphites", "sulfites", "metabisulphite",
        "metabisulfite", "sodium metabisulphite", "potassium metabisulphite",
        "e220", "e221", "e222", "e223", "e224", "e226", "e227", "e228",
        "ins 220", "ins 223", "ins 224",
    ],
}

# Precompile word-boundary patterns for accurate deterministic matching
_COMPILED_PATTERNS: dict[str, list[tuple[str, re.Pattern[str]]]] = {
    allergen: [
        (term, re.compile(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", re.IGNORECASE))
        for term in terms
    ]
    for allergen, terms in ALLERGEN_SYNONYMS.items()
}


def detect_allergens(
    ingredients: Iterable[str],
    raw_text: str = "",
    extra_ai_allergens: Iterable[str] = (),
) -> list[AllergenHit]:
    """Match ingredients and raw label text deterministically, then merge any optional AI hints."""
    haystack = " | ".join(list(ingredients) + ([raw_text] if raw_text else []))
    hits: dict[str, AllergenHit] = {}

    for allergen, patterns in _COMPILED_PATTERNS.items():
        matched = [term for term, rx in patterns if rx.search(haystack)]
        if matched:
            # Deduplicate preserving order
            unique_terms = list(dict.fromkeys(matched))
            hits[allergen] = AllergenHit(
                allergen=allergen,
                matched_terms=unique_terms,
                source="deterministic",
            )

    for ai_name in extra_ai_allergens:
        cleaned = ai_name.strip()
        if not cleaned:
            continue
        if not any(existing.lower() == cleaned.lower() for existing in hits):
            hits[cleaned] = AllergenHit(
                allergen=cleaned,
                matched_terms=["AI-flagged"],
                source="client_ai",
            )

    return list(hits.values())
