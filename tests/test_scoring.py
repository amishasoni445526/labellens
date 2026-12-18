"""Unit tests for deterministic Nutri-Score 2023 scoring & serving-size normalization."""

from api.schemas import NutritionInput
from api.services.scoring import calculate_nutrition_score, parse_serving_grams


def test_parse_serving_grams() -> None:
    assert parse_serving_grams("30g") == 30.0
    assert parse_serving_grams("1 bowl (45.5 g)") == 45.5
    assert parse_serving_grams("250 ml") == 250.0
    assert parse_serving_grams("1 piece") is None


def test_healthy_oats_scores_grade_a() -> None:
    nutrition = NutritionInput(
        energy_kcal=370,
        sugars_g=1.2,
        saturated_fat_g=1.1,
        trans_fat_g=0.0,
        salt_g=0.01,
        fibre_g=10.0,
        protein_g=13.5,
        basis="per_100g",
    )
    res = calculate_nutrition_score(nutrition, "100g")
    # Energy ~1548 kJ -> 4 pts, sugars -> 0, sat fat -> 1, salt -> 0 => N=5 (<11 so protein counts!)
    # Fibre > 7.4 -> 5, Protein 13.5 -> 5 => P=10 => NS = -5 => ~90/100 => A
    assert res["negative_points"]["total"] == 5
    assert res["positive_points"]["protein_capped_by_nutriscore_rule"] is False
    assert res["positive_points"]["total"] == 10
    assert res["score_grade"] == "A"
    assert res["score_numeric"] >= 80


def test_junk_snack_hits_protein_cap_and_low_grade() -> None:
    nutrition = NutritionInput(
        energy_kcal=540,
        sugars_g=32.0,
        saturated_fat_g=11.0,
        trans_fat_g=1.2,  # triggers +2 trans fat penalty
        sodium_mg=950,    # 950mg sodium = 2.375g salt
        fibre_g=1.5,
        protein_g=10.0,   # must be capped to 0 because N >= 11!
        basis="per_100g",
    )
    res = calculate_nutrition_score(nutrition, "100g")
    assert res["negative_points"]["total"] >= 11
    assert res["negative_points"]["trans_fat_penalty"] == 2
    assert res["positive_points"]["protein_capped_by_nutriscore_rule"] is True
    assert res["positive_points"]["protein"] == 0
    assert res["score_grade"] in ("D", "E")
    assert res["score_numeric"] < 50


def test_per_serving_normalization_matches_per_100g() -> None:
    per_100g = NutritionInput(
        energy_kcal=400, sugars_g=10.0, saturated_fat_g=2.0, salt_g=0.5, fibre_g=5.0, protein_g=8.0, basis="per_100g"
    )
    per_serving = NutritionInput(
        energy_kcal=100, sugars_g=2.5, saturated_fat_g=0.5, salt_g=0.125, fibre_g=1.25, protein_g=2.0, basis="per_serving"
    )
    r1 = calculate_nutrition_score(per_100g, "100g")
    r2 = calculate_nutrition_score(per_serving, "1 pack (25g)")
    assert r1["score_numeric"] == r2["score_numeric"]
    assert r1["score_grade"] == r2["score_grade"]


def test_missing_fields_add_partial_data_note() -> None:
    partial = NutritionInput(sugars_g=5.0)
    res = calculate_nutrition_score(partial, "100g")
    assert any("Partial nutrition data" in note for note in res["notes"])
    assert 0 <= res["score_numeric"] <= 100


def test_completely_empty_nutrition_returns_na_instead_of_fake_a() -> None:
    empty = NutritionInput()
    res = calculate_nutrition_score(empty, "100g")
    assert res["score_grade"] == "N/A"
    assert res["score_numeric"] is None
    assert res["is_complete"] is False
    assert any("No nutrition values" in note for note in res["notes"])


def test_beverage_scoring_penalizes_sugary_soda() -> None:
    soda = NutritionInput(energy_kcal=42, sugars_g=10.6, basis="per_100g")
    res = calculate_nutrition_score(soda, "100ml", product_category="beverage")
    assert res["product_category"] == "beverage"
    assert res["score_grade"] in ("D", "E")

    water = NutritionInput(energy_kcal=0, sugars_g=0, salt_g=0, basis="per_100g")
    w_res = calculate_nutrition_score(water, "100ml", product_category="beverage")
    assert w_res["score_grade"] == "A"
