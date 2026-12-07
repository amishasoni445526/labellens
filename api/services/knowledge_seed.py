"""Curated seed dictionary of common food ingredients, E-numbers, and INS codes."""

import re

SEED_KNOWLEDGE: dict[str, dict[str, str]] = {
    "sugar": {
        "display_name": "Sugar (Sucrose)",
        "category": "sweetener",
        "explanation": "Refined sweetening carbohydrate extracted from sugarcane or sugar beets, used for sweetness, browning, and texture.",
        "health_concerns": "High intake of added sugars contributes to weight gain, blood glucose spikes, dental caries, and metabolic risk.",
    },
    "high fructose corn syrup": {
        "display_name": "High Fructose Corn Syrup (HFCS)",
        "category": "sweetener",
        "explanation": "Liquid sweetener made from corn starch where part of the glucose is converted to fructose.",
        "health_concerns": "Excessive consumption is linked to elevated triglycerides, fatty liver risk, and insulin resistance.",
    },
    "maltodextrin": {
        "display_name": "Maltodextrin",
        "category": "thickener / filler",
        "explanation": "Easily digestible starch-derived polysaccharide used as a bulking agent, carrier for flavors, or thickener.",
        "health_concerns": "Has a very high glycemic index (~85-105), causing rapid blood sugar spikes.",
    },
    "palm oil": {
        "display_name": "Palm Oil",
        "category": "fat / oil",
        "explanation": "Vegetable oil derived from oil palm fruit, widely used for crispiness and shelf stability.",
        "health_concerns": "High in saturated fat (~50%), which can raise LDL cholesterol when consumed frequently.",
    },
    "palmolein": {
        "display_name": "Palmolein Oil",
        "category": "fat / oil",
        "explanation": "Liquid fraction obtained from refining palm oil, commonly used for frying snacks.",
        "health_concerns": "Contains notable saturated fat; repeated high-heat frying can produce oxidized lipids.",
    },
    "partially hydrogenated vegetable oil": {
        "display_name": "Partially Hydrogenated Vegetable Oil",
        "category": "trans fat",
        "explanation": "Chemically hardened vegetable fat used to extend shelf life and create flaky or creamy textures.",
        "health_concerns": "Primary industrial source of artificial trans fats, strongly linked to heart disease.",
    },
    "salt": {
        "display_name": "Salt (Sodium Chloride)",
        "category": "seasoning / preservative",
        "explanation": "Mineral seasoning that enhances flavor and inhibits microbial spoilage.",
        "health_concerns": "Excess sodium intake raises blood pressure and cardiovascular risk.",
    },
    "wheat flour": {
        "display_name": "Wheat Flour",
        "category": "grain / base",
        "explanation": "Powder milled from wheat kernels forming the structural base of baked and fried snacks.",
        "health_concerns": "Contains gluten; unsafe for celiac disease or wheat allergy. Refined versions are lower in fibre.",
    },
    "maida": {
        "display_name": "Refined Wheat Flour (Maida)",
        "category": "grain / base",
        "explanation": "Finely milled, bleached wheat flour with bran and germ removed.",
        "health_concerns": "Low in dietary fibre and micronutrients; causes faster blood glucose rises than whole wheat.",
    },
    "soy lecithin": {
        "display_name": "Soy Lecithin (E322)",
        "category": "emulsifier",
        "explanation": "Phospholipid mixture extracted from soybeans that keeps oil and water/cocoa blended smoothly.",
        "health_concerns": "Derived from soy (a major allergen), though generally recognized as safe in small amounts.",
    },
    "e322": {
        "display_name": "Lecithins (E322 / INS 322)",
        "category": "emulsifier",
        "explanation": "Natural emulsifier (usually from soy or sunflower) that prevents separation in chocolate and baked goods.",
        "health_concerns": "Safe for most people; check source if allergic to soy or eggs.",
    },
    "e330": {
        "display_name": "Citric Acid (E330 / INS 330)",
        "category": "acidity regulator",
        "explanation": "Weak organic acid naturally found in citrus fruits, used to add tartness and preserve freshness.",
        "health_concerns": "Generally safe; very high acidic beverage intake can erode tooth enamel over time.",
    },
    "citric acid": {
        "display_name": "Citric Acid (E330)",
        "category": "acidity regulator",
        "explanation": "Organic acid used for tangy flavor, pH control, and antioxidant preservation.",
        "health_concerns": "Generally safe in food quantities.",
    },
    "e300": {
        "display_name": "Ascorbic Acid / Vitamin C (E300 / INS 300)",
        "category": "antioxidant",
        "explanation": "Vitamin C added to prevent browning and oxidation in juices and packaged foods.",
        "health_concerns": "Safe and nutritionally beneficial.",
    },
    "e211": {
        "display_name": "Sodium Benzoate (E211 / INS 211)",
        "category": "preservative",
        "explanation": "Synthetic preservative that stops mold, yeast, and bacteria growth in acidic drinks and sauces.",
        "health_concerns": "May trigger mild sensitivity in some individuals; avoid combining with vitamin C under high heat/light (benzene risk).",
    },
    "sodium benzoate": {
        "display_name": "Sodium Benzoate (E211)",
        "category": "preservative",
        "explanation": "Antimicrobial preservative commonly used in sodas, pickles, and condiments.",
        "health_concerns": "Approved within limits, though some people prefer minimizing synthetic preservatives.",
    },
    "e202": {
        "display_name": "Potassium Sorbate (E202 / INS 202)",
        "category": "preservative",
        "explanation": "Mild preservative effective against molds and yeasts in cheese, baked goods, and dips.",
        "health_concerns": "Low toxicity and widely considered one of the gentler food preservatives.",
    },
    "e621": {
        "display_name": "Monosodium Glutamate / MSG (E621 / INS 621)",
        "category": "flavour enhancer",
        "explanation": "Sodium salt of glutamic acid that boosts savory (umami) flavor in soups, chips, and noodles.",
        "health_concerns": "Safe for the general population within normal diet; contributes slightly to total sodium intake.",
    },
    "monosodium glutamate": {
        "display_name": "Monosodium Glutamate / MSG (E621)",
        "category": "flavour enhancer",
        "explanation": "Savory umami flavor enhancer used in seasoned snacks and instant noodles.",
        "health_concerns": "Generally safe; a small subset of individuals report temporary sensitivity to large doses.",
    },
    "e950": {
        "display_name": "Acesulfame Potassium (E950 / INS 950)",
        "category": "sweetener",
        "explanation": "Calorie-free artificial sweetener roughly 200 times sweeter than sugar, often blended with sucralose or aspartame.",
        "health_concerns": "Approved within ADI limits; ongoing research debates long-term gut microbiome effects of non-nutritive sweeteners.",
    },
    "e951": {
        "display_name": "Aspartame (E951 / INS 951)",
        "category": "sweetener",
        "explanation": "Low-calorie artificial sweetener used in diet beverages and sugar-free gums.",
        "health_concerns": "Unsafe for people with phenylketonuria (PKU) due to phenylalanine content.",
    },
    "e955": {
        "display_name": "Sucralose (E955 / INS 955)",
        "category": "sweetener",
        "explanation": "Zero-calorie chlorinated sugar derivative ~600 times sweeter than sucrose.",
        "health_concerns": "Approved within daily intake limits; high-heat baking with sucralose is discouraged.",
    },
    "e102": {
        "display_name": "Tartrazine / Yellow 5 (E102 / INS 102)",
        "category": "colour",
        "explanation": "Synthetic lemon-yellow food dye used in candies, beverages, and snacks.",
        "health_concerns": "Must carry a hyperactivity warning in the EU; may trigger allergic-like reactions in aspirin-sensitive individuals.",
    },
    "e110": {
        "display_name": "Sunset Yellow FCF (E110 / INS 110)",
        "category": "colour",
        "explanation": "Synthetic orange-yellow azo dye used in drinks, desserts, and chips.",
        "health_concerns": "Linked in some studies to hyperactivity in sensitive children; restricted or labeled with warnings in the EU.",
    },
    "e129": {
        "display_name": "Allura Red AC (E129 / INS 129)",
        "category": "colour",
        "explanation": "Synthetic bright red food coloring used in sodas, cereals, and confectionery.",
        "health_concerns": "Associated with EU warning labels regarding attention and activity in children.",
    },
    "e150d": {
        "display_name": "Sulfite Ammonia Caramel (E150d / INS 150d)",
        "category": "colour",
        "explanation": "Dark brown caramel coloring widely used in cola beverages and sauces.",
        "health_concerns": "Contains trace sulfites and processing byproduct 4-MEI, regulated to safe limits.",
    },
    "e415": {
        "display_name": "Xanthan Gum (E415 / INS 415)",
        "category": "thickener / stabilizer",
        "explanation": "Fermentation-derived soluble fibre that thickens sauces, dressings, and gluten-free batters.",
        "health_concerns": "Safe for most people; very large amounts can cause mild bloating.",
    },
    "e412": {
        "display_name": "Guar Gum (E412 / INS 412)",
        "category": "thickener / stabilizer",
        "explanation": "Natural plant-based gum from guar beans used to bind water and improve creaminess.",
        "health_concerns": "Generally safe soluble fibre.",
    },
    "e471": {
        "display_name": "Mono- and Diglycerides of Fatty Acids (E471 / INS 471)",
        "category": "emulsifier",
        "explanation": "Emulsifier made from plant or animal fats that keeps bread soft and ice cream smooth.",
        "health_concerns": "Generally recognized as safe; may be plant- or animal-derived depending on manufacturer.",
    },
    "e500": {
        "display_name": "Sodium Carbonates / Baking Soda (E500 / INS 500)",
        "category": "raising agent",
        "explanation": "Leavening and acidity-regulating agent used in biscuits, cakes, and crackers.",
        "health_concerns": "Safe; contributes slightly to sodium content.",
    },
    "e319": {
        "display_name": "TBHQ (E319 / INS 319)",
        "category": "antioxidant",
        "explanation": "Synthetic antioxidant added to oils and fried snacks to prevent rancidity.",
        "health_concerns": "Regulated to very low concentrations; excess intake in animal studies raised toxicity concerns.",
    },
    "e320": {
        "display_name": "BHA (E320 / INS 320)",
        "category": "antioxidant",
        "explanation": "Synthetic antioxidant preservative used in fats, cereals, and packaged snacks.",
        "health_concerns": "Classified as a possible carcinogen in high-dose animal studies; restricted in some regions.",
    },
    "e321": {
        "display_name": "BHT (E321 / INS 321)",
        "category": "antioxidant",
        "explanation": "Synthetic preservative used to keep fats and oils from oxidizing.",
        "health_concerns": "Debated safety profile at high exposures; many brands are phasing it out.",
    },
    "e250": {
        "display_name": "Sodium Nitrite (E250 / INS 250)",
        "category": "preservative",
        "explanation": "Curing agent used in processed meats to preserve pink color and prevent botulism.",
        "health_concerns": "Can form nitrosamines under high heat; frequent processed meat intake is linked to higher colorectal risk.",
    },
    "cocoa": {
        "display_name": "Cocoa Solids / Cocoa Powder",
        "category": "flavouring / base",
        "explanation": "Roasted, ground cacao bean solids providing chocolate flavor and natural polyphenols.",
        "health_concerns": "Safe; contains small amounts of natural caffeine and theobromine.",
    },
    "milk solids": {
        "display_name": "Milk Solids",
        "category": "dairy / allergen",
        "explanation": "Dehydrated milk proteins, lactose, and minerals used for creaminess and nutrition.",
        "health_concerns": "Major allergen (milk) and source of lactose for lactose-intolerant individuals.",
    },
    "whey": {
        "display_name": "Whey / Whey Protein",
        "category": "dairy / protein",
        "explanation": "Fast-digesting dairy protein separated during cheesemaking.",
        "health_concerns": "Contains milk allergens and sometimes lactose.",
    },
    "oats": {
        "display_name": "Whole Grain Oats",
        "category": "whole grain",
        "explanation": "Cereal grain rich in beta-glucan soluble dietary fibre.",
        "health_concerns": "Naturally nutritious; may contain trace gluten unless certified gluten-free.",
    },
    "water": {
        "display_name": "Water",
        "category": "base",
        "explanation": "Purified water used as a solvent, hydration medium, or beverage base.",
        "health_concerns": "None.",
    },
    "almonds": {
        "display_name": "Almonds",
        "category": "tree nut / whole food",
        "explanation": "Nutrient-dense tree nuts rich in vitamin E, healthy monounsaturated fats, and protein.",
        "health_concerns": "Major tree nut allergen; unsafe for individuals with nut allergies.",
    },
    "peanuts": {
        "display_name": "Peanuts",
        "category": "legume / allergen",
        "explanation": "Protein- and fat-rich legumes widely used in snacks, bars, and spreads.",
        "health_concerns": "Major food allergen capable of causing severe anaphylactic reactions.",
    },
    "butter": {
        "display_name": "Butter",
        "category": "dairy fat",
        "explanation": "Dairy fat churned from milk cream, used for richness and flaky pastry texture.",
        "health_concerns": "Contains milk allergen and high saturated fat.",
    },
}

# Alias map so INS / E-code variants resolve cleanly to the same seed entry
_CODE_PATTERN = re.compile(r"\b(?:e|ins)\s*[-]?\s*(\d{3,4}[a-z]?)\b", re.IGNORECASE)


def normalize_ingredient_name(raw_name: str) -> str:
    """Normalize an ingredient string or E/INS code for consistent cache lookup."""
    cleaned = re.sub(r"\([^)]*\)", " ", raw_name).strip().lower()
    cleaned = re.sub(r"[^a-z0-9\s]", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    # Check if raw text contains an E-number or INS code (e.g. "INS 322" or "E-330")
    code_match = _CODE_PATTERN.search(raw_name)
    if code_match:
        code_key = f"e{code_match.group(1).lower()}"
        if code_key in SEED_KNOWLEDGE:
            return code_key

    return cleaned or raw_name.strip().lower()


def lookup_seed_knowledge(raw_name: str) -> dict[str, str] | None:
    """Look up a normalized ingredient or E/INS code in the curated seed dictionary."""
    norm = normalize_ingredient_name(raw_name)
    if norm in SEED_KNOWLEDGE:
        return SEED_KNOWLEDGE[norm]

    # Partial match against seed keys for common phrases like "refined wheat flour (maida)"
    lowered = raw_name.lower()
    for key, entry in SEED_KNOWLEDGE.items():
        if len(key) >= 4 and re.search(rf"\b{re.escape(key)}\b", lowered):
            return entry
    return None
