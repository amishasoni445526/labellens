"""Deterministic allergen detection (Contains vs May Contain), dietary flags, and sugar/dominance checks."""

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
        "fish oil", "fish sauce",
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

SUGAR_ALIASES: tuple[str, ...] = (
    "sugar", "cane sugar", "brown sugar", "invert sugar", "invert syrup", "sucrose",
    "fructose", "glucose", "glucose syrup", "dextrose", "maltose", "maltodextrin",
    "corn syrup", "high fructose corn syrup", "hfcs", "jaggery", "honey", "maple syrup",
    "agave", "molasses", "rice syrup", "date syrup", "liquid glucose", "caramel",
)

REFINED_OR_PALM_TERMS: tuple[str, ...] = (
    "maida", "refined wheat", "refined flour", "palm oil", "palmolein",
    "hydrogenated", "shortening", "interesterified",
)

NON_VEG_TERMS: tuple[str, ...] = (
    "meat", "chicken", "beef", "pork", "bacon", "ham", "lard", "tallow",
    "gelatin", "gelatine", "fish", "anchovy", "anchovies", "salmon", "tuna",
    "cod", "sardine", "shrimp", "prawn", "crab", "lobster", "oyster", "mussel",
    "squid", "shellfish", "carmine", "cochineal", "e120", "ins 120", "isinglass",
    "rennet",
)

EGG_TERMS: tuple[str, ...] = (
    "egg", "eggs", "egg white", "egg yolk", "egg powder", "albumin", "albumen",
    "ovalbumin", "lysozyme", "mayonnaise",
)

DAIRY_TERMS: tuple[str, ...] = (
    "milk", "whey", "casein", "caseinate", "lactose", "butter", "ghee", "cream",
    "cheese", "yogurt", "curd", "buttermilk", "milk solids", "honey",
)

JAIN_AVOID_TERMS: tuple[str, ...] = (
    "onion", "garlic", "potato", "carrot", "beetroot", "radish", "turnip",
    "ginger", "shallot", "leek", "mushroom", "yeast",
)

ARTIFICIAL_COLOUR_TERMS: tuple[str, ...] = (
    "tartrazine", "e102", "ins 102", "sunset yellow", "e110", "ins 110",
    "allura red", "e129", "ins 129", "ponceau", "e124", "ins 124",
    "carmoisine", "e122", "ins 122", "brilliant blue", "e133", "ins 133",
    "indigo carmine", "e132", "ins 132", "erythrosine", "e127", "ins 127",
    "artificial colour", "artificial color", "synthetic food colour", "permitted synthetic",
)

PALM_OIL_TERMS: tuple[str, ...] = (
    "palm oil", "palmolein", "palm kernel", "palm stearin", "fractionated palm",
)

MAY_CONTAIN_SPLIT_RE = re.compile(
    r"(may\s+contain(?:\s+traces\s+of)?|traces\s+of|processed\s+(?:in|on)|manufactured\s+(?:in|on)|shared\s+equipment)",
    re.IGNORECASE,
)

# Precompile word-boundary patterns for accurate deterministic matching
_COMPILED_PATTERNS: dict[str, list[tuple[str, re.Pattern[str]]]] = {
    allergen: [
        (term, re.compile(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", re.IGNORECASE))
        for term in terms
    ]
    for allergen, terms in ALLERGEN_SYNONYMS.items()
}


def word_match_terms(text: str, terms: Iterable[str]) -> list[str]:
    """Return unique terms that appear in text on proper word boundaries."""
    if not text:
        return []
    found: list[str] = []
    for term in terms:
        cleaned = term.strip()
        if not cleaned:
            continue
        if re.search(rf"(?<![a-z0-9]){re.escape(cleaned)}(?![a-z0-9])", text, re.IGNORECASE):
            found.append(cleaned)
    return list(dict.fromkeys(found))


def _split_contains_and_traces(raw_text: str) -> tuple[str, str]:
    """Split raw label text into primary ingredients section and 'may contain' / traces section."""
    if not raw_text:
        return "", ""
    parts = MAY_CONTAIN_SPLIT_RE.split(raw_text, maxsplit=1)
    if len(parts) < 3:
        return raw_text, ""
    return parts[0], f"{parts[1]} {parts[2]}"


def detect_allergens(
    ingredients: Iterable[str],
    raw_text: str = "",
    extra_ai_allergens: Iterable[str] = (),
    custom_avoid_terms: Iterable[str] = (),
) -> list[AllergenHit]:
    """Match allergens deterministically, separating 'contains' from 'may_contain' traces."""
    ing_list = [i for i in ingredients if i and i.strip()]
    contains_raw, traces_raw = _split_contains_and_traces(raw_text)

    contains_haystack = " | ".join(ing_list + ([contains_raw] if contains_raw else []))
    hits: dict[str, AllergenHit] = {}

    for allergen, patterns in _COMPILED_PATTERNS.items():
        matched = [term for term, rx in patterns if rx.search(contains_haystack)]
        if matched:
            hits[allergen] = AllergenHit(
                allergen=allergen,
                matched_terms=list(dict.fromkeys(matched)),
                source="deterministic",
                severity="contains",
            )

    if traces_raw:
        for allergen, patterns in _COMPILED_PATTERNS.items():
            if allergen in hits:
                continue
            matched = [term for term, rx in patterns if rx.search(traces_raw)]
            if matched:
                hits[allergen] = AllergenHit(
                    allergen=allergen,
                    matched_terms=list(dict.fromkeys(matched)),
                    source="deterministic",
                    severity="may_contain",
                )

    # Custom user-specified avoid terms (e.g. "aspartame", "msg", "palm oil")
    full_haystack = " | ".join(ing_list + ([raw_text] if raw_text else []))
    for custom in custom_avoid_terms:
        cleaned = custom.strip()
        if not cleaned:
            continue
        if word_match_terms(full_haystack, [cleaned]):
            label = f"Custom Avoid: {cleaned}"
            if label not in hits:
                hits[label] = AllergenHit(
                    allergen=label,
                    matched_terms=[cleaned],
                    source="custom_avoid",
                    severity="contains",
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
                severity="contains",
            )

    return list(hits.values())


def analyze_dietary_and_processing(
    ingredients: Iterable[str],
    raw_text: str = "",
    off_tags: Iterable[str] = (),
) -> dict:
    """Detect hidden sugar aliases, top-3 dominance, dietary flags, and artificial additives."""
    ing_list = [i.strip() for i in ingredients if i and i.strip()]
    ing_text = " | ".join(ing_list)
    full_text = f"{ing_text} | {raw_text}" if raw_text else ing_text
    tag_set = {t.lower() for t in off_tags if t}

    hidden_sugars = word_match_terms(ing_text, SUGAR_ALIASES)
    artificial_colours = word_match_terms(full_text, ARTIFICIAL_COLOUR_TERMS)
    palm_hits = word_match_terms(full_text, PALM_OIL_TERMS)
    non_veg_hits = word_match_terms(ing_text, NON_VEG_TERMS)
    egg_hits = word_match_terms(ing_text, EGG_TERMS)
    dairy_hits = word_match_terms(ing_text, DAIRY_TERMS)
    jain_hits = word_match_terms(ing_text, JAIN_AVOID_TERMS)

    top_three = ing_list[:3]
    top_three_text = " | ".join(top_three)
    top_three_flags = list(
        dict.fromkeys(
            word_match_terms(top_three_text, SUGAR_ALIASES)
            + word_match_terms(top_three_text, REFINED_OR_PALM_TERMS)
        )
    )

    # Combine deterministic checks with Open Food Facts analysis tags when present
    is_palm_oil_free = (
        ("en:palm-oil-free" in tag_set and not palm_hits)
        or (bool(ing_list) and not palm_hits and "en:palm-oil" not in tag_set)
    )
    is_vegetarian = (
        not non_veg_hits
        and not egg_hits
        and "en:non-vegetarian" not in tag_set
    ) if (ing_list or tag_set) else None
    is_vegan = (
        not non_veg_hits
        and not egg_hits
        and not dairy_hits
        and "en:non-vegan" not in tag_set
    ) if (ing_list or tag_set) else None
    is_eggless = (not egg_hits) if ing_list else None
    is_jain = (not non_veg_hits and not egg_hits and not jain_hits) if ing_list else None

    if "en:vegan" in tag_set and not non_veg_hits and not egg_hits and not dairy_hits:
        is_vegan = True
    if "en:vegetarian" in tag_set and not non_veg_hits and not egg_hits:
        is_vegetarian = True

    return {
        "hidden_sugars": hidden_sugars,
        "hidden_sugar_count": len(hidden_sugars),
        "top_three_ingredients": top_three,
        "top_three_warnings": top_three_flags,
        "artificial_colours": artificial_colours,
        "palm_oil_terms": palm_hits,
        "contains_gelatin": bool(word_match_terms(ing_text, ("gelatin", "gelatine"))),
        "dietary_flags": {
            "vegetarian": is_vegetarian,
            "vegan": is_vegan,
            "eggless": is_eggless,
            "jain_friendly": is_jain,
            "palm_oil_free": is_palm_oil_free if (ing_list or tag_set) else None,
            "no_artificial_colours": (not artificial_colours) if ing_list else None,
        },
        "non_veg_terms": non_veg_hits,
    }
