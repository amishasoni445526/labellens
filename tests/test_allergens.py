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


def test_gelatin_not_fish_and_may_contain_split() -> None:
    hits = detect_allergens(
        ["Sugar", "Gelatin", "Citric Acid"],
        raw_text="Ingredients: Sugar, Gelatin, Citric Acid. May contain traces of peanuts and milk.",
    )
    by_name = {h.allergen: h for h in hits}
    assert "Fish" not in by_name
    assert by_name["Peanuts"].severity == "may_contain"
    assert by_name["Milk"].severity == "may_contain"


def test_dietary_and_hidden_sugar_analysis() -> None:
    from api.services.allergens import analyze_dietary_and_processing

    res = analyze_dietary_and_processing(
        ["Sugar", "Palm Oil", "Maida", "Maltodextrin", "Milk Solids"],
        raw_text="Tartrazine (E102)",
    )
    assert "sugar" in res["hidden_sugars"]
    assert "maltodextrin" in res["hidden_sugars"]
    assert res["top_three_warnings"]
    assert res["dietary_flags"]["palm_oil_free"] is False
    assert res["dietary_flags"]["vegan"] is False
    assert res["dietary_flags"]["no_artificial_colours"] is False
