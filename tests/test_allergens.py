"""Unit tests for deterministic allergen keyword/synonym matching."""

from api.services.allergens import detect_allergens


def test_detects_milk_soy_gluten_and_sulphites_synonyms() -> None:
    ingredients = [
        "Refined Wheat Flour (Maida)",
        "Whey Powder",
        "Soy Lecithin",
        "Preservative (INS 223)",
        "Nutmeg",
    ]
    hits = detect_allergens(ingredients, raw_text="")
    by_name = {h.allergen: h for h in hits}

    assert "Gluten / Wheat" in by_name
    assert "Milk" in by_name
    assert "Soy" in by_name
    assert "Sulphites" in by_name
    # 'Nutmeg' must NOT falsely match Tree Nuts or Peanuts!
    assert "Tree Nuts" not in by_name
    assert "Peanuts" not in by_name


def test_merges_client_ai_allergens_only_when_not_already_matched() -> None:
    hits = detect_allergens(
        ["Casein", "Sugar"],
        extra_ai_allergens=["Milk", "Lupin"],
    )
    by_name = {h.allergen: h for h in hits}
    assert by_name["Milk"].source == "deterministic"
    assert by_name["Lupin"].source == "client_ai"
