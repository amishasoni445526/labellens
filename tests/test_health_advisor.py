"""Tests for the personalized health & fitness report generator."""

from api.models import User
from api.schemas import AllergenHit, NutritionInput
from api.services.health_advisor import generate_custom_health_report
from api.services.scoring import calculate_nutrition_score


def test_pcod_user_high_sugar_product_returns_avoid() -> None:
    user = User(
        email="pcod@example.com",
        username="pcod_user",
        password_hash="x",
        gender="female",
        weight_kg=65.0,
        height_cm=162.0,
        fitness_goal="fat_loss",
        medical_conditions_json=["PCOD / PCOS"],
    )
    score = calculate_nutrition_score(
        NutritionInput(energy_kcal=510, sugars_g=28.0, saturated_fat_g=10.0, salt_g=0.5, protein_g=4.0),
        "100g",
    )
    report = generate_custom_health_report(
        user=user,
        product_name="Choco Cream Biscuit",
        ingredients=["Refined Wheat Flour (Maida)", "Sugar", "Palm Oil"],
        score_result=score,
        allergens=[],
    )
    assert report.verdict == "Avoid"
    assert report.safe_serving_grams == 0


def test_missing_nutrition_evaluates_ingredients_without_fake_zeros() -> None:
    user = User(
        email="pcod2@example.com",
        username="pcod2",
        password_hash="x",
        gender="female",
        weight_kg=60.0,
        height_cm=162.0,
        fitness_goal="general_wellness",
        medical_conditions_json=["PCOD / PCOS", "Hypertension (High BP)"],
    )
    score = calculate_nutrition_score(NutritionInput(), "100g")
    assert score["score_grade"] == "N/A"
    report = generate_custom_health_report(
        user=user,
        product_name="NAMKEEN",
        ingredients=["Rice Meal (44%)", "Corn Meal (23%)", "Edible Vegetable Oil", "Iodised Salt", "Sugar", "Maltodextrin"],
        score_result=score,
        allergens=[],
    )
    assert report.verdict == "Limit"
    assert report.safe_serving_grams == 25
    joined = " ".join(report.condition_impacts)
    assert "0.0g/100g" not in joined
    assert "0 kcal" not in report.gym_fitness_fit
    assert "rice meal" in joined.lower() or "maltodextrin" in joined.lower()
    assert any("PCOD/PCOS" in line for line in report.condition_impacts)


def test_gym_user_high_protein_oats_returns_safe() -> None:
    user = User(
        email="gym@example.com",
        username="gym_bro",
        password_hash="x",
        gender="male",
        weight_kg=78.0,
        height_cm=178.0,
        fitness_goal="muscle_gain_gym",
        medical_conditions_json=[],
    )
    score = calculate_nutrition_score(
        NutritionInput(energy_kcal=370, sugars_g=1.2, saturated_fat_g=1.1, salt_g=0.01, fibre_g=10.0, protein_g=14.0),
        "100g",
    )
    report = generate_custom_health_report(
        user=user,
        product_name="Rolled Oats",
        ingredients=["Whole Grain Oats"],
        score_result=score,
        allergens=[],
    )
    assert report.verdict == "Safe"
    assert "protein" in report.gym_fitness_fit.lower()


def test_celiac_user_wheat_product_is_hard_avoid() -> None:
    user = User(
        email="celiac@example.com",
        username="celiac_user",
        password_hash="x",
        gender="female",
        weight_kg=55.0,
        height_cm=160.0,
        fitness_goal="general_wellness",
        medical_conditions_json=["Celiac / Gluten Intolerance"],
    )
    score = calculate_nutrition_score(
        NutritionInput(energy_kcal=350, sugars_g=2.0, saturated_fat_g=1.0, salt_g=0.4, fibre_g=5.0, protein_g=10.0),
        "100g",
    )
    report = generate_custom_health_report(
        user=user,
        product_name="Whole Wheat Bread",
        ingredients=["Whole Wheat Flour", "Water", "Salt"],
        score_result=score,
        allergens=[AllergenHit(allergen="Gluten / Wheat", matched_terms=["wheat"], source="deterministic")],
    )
    assert report.verdict == "Avoid"
    assert report.safe_serving_grams == 0


def test_dietary_preference_and_custom_avoid_return_avoid() -> None:
    user = User(
        email="vegan@example.com",
        username="vegan_user",
        password_hash="x",
        gender="prefer_not_to_say",
        fitness_goal="general_wellness",
        medical_conditions_json=[],
        dietary_preferences_json=["vegan", "palm_oil_free"],
        custom_avoid_json=["aspartame"],
    )
    score = calculate_nutrition_score(NutritionInput(energy_kcal=200, sugars_g=4.0, protein_g=5.0), "100g")
    report = generate_custom_health_report(
        user=user,
        product_name="Protein Shake",
        ingredients=["Whey Protein", "Palm Oil", "Aspartame"],
        score_result=score,
        allergens=[],
    )
    assert report.verdict == "Avoid"
    assert report.safe_serving_grams == 0
    joined = " ".join(report.condition_impacts).lower()
    assert "vegan" in joined
    assert "palm" in joined
    assert "aspartame" in joined
    assert report.recommended_swaps
    for swap in report.recommended_swaps:
        assert "yogurt" not in swap.name.lower()
        assert "amazon.in/s?k=" in swap.links["amazon"]
        assert "swiggy.com/instamart/search?query=" in swap.links["swiggy"]
        assert "blinkit.com/s/?q=" in swap.links["blinkit"]
        assert "zomato.com/search?q=" in swap.links["zomato"]
        assert "bigbasket.com/ps/?q=" in swap.links["bigbasket"]


def test_celiac_hard_stop_disables_compensation_and_filters_oats_swap() -> None:
    user = User(
        email="celiac2@example.com",
        username="celiac2",
        password_hash="x",
        medical_conditions_json=["Celiac / Gluten Intolerance", "Nut / Peanut Allergy"],
    )
    score = calculate_nutrition_score(NutritionInput(energy_kcal=420, sugars_g=18.0, salt_g=0.5), "30g")
    report = generate_custom_health_report(
        user=user,
        product_name="Almond Wheat Cookie",
        ingredients=["Wheat Flour", "Almonds", "Sugar"],
        score_result=score,
        allergens=[
            AllergenHit(allergen="Gluten / Wheat", matched_terms=["wheat"], source="deterministic"),
            AllergenHit(allergen="Tree Nuts", matched_terms=["almond"], source="deterministic"),
        ],
        serving_size="30g",
    )
    assert report.verdict == "Avoid"
    assert report.can_compensate is False
    assert any("cannot compensate" in tip.lower() for tip in report.compensation_tips)
    assert all("almond" not in s.name.lower() and "oats" not in s.name.lower() for s in report.recommended_swaps)


def test_personalized_toggle_off_returns_general_report() -> None:
    user = User(
        email="toggle@example.com",
        username="toggle_u",
        password_hash="x",
        medical_conditions_json=["Celiac / Gluten Intolerance", "Diabetes / Prediabetes"],
        custom_avoid_json=["wheat"],
    )
    score = calculate_nutrition_score(NutritionInput(energy_kcal=350, sugars_g=3.0, fibre_g=5.0, protein_g=9.0, salt_g=0.2), "100g")
    general = generate_custom_health_report(
        user=user,
        product_name="Whole Wheat Toast",
        ingredients=["Whole Wheat Flour", "Water"],
        score_result=score,
        allergens=[AllergenHit(allergen="Gluten / Wheat", matched_terms=["wheat"], source="deterministic")],
        use_personalized=False,
    )
    assert general.is_personalized is False
    assert general.verdict == "Safe"
    assert not any("celiac" in line.lower() for line in general.condition_impacts)


def test_kidney_care_compensation_avoids_blanket_potassium_advice() -> None:
    user = User(
        email="kidney@example.com",
        username="kidney_u",
        password_hash="x",
        medical_conditions_json=["Kidney Care"],
    )
    score = calculate_nutrition_score(NutritionInput(energy_kcal=450, sugars_g=2.0, sodium_mg=900, protein_g=6.0), "100g")
    report = generate_custom_health_report(
        user=user,
        product_name="Salted Chips",
        ingredients=["Potato", "Oil", "Salt"],
        score_result=score,
        allergens=[],
    )
    assert report.can_compensate is True
    assert any("kidney care note" in tip.lower() for tip in report.compensation_tips)
    assert all("coconut water" not in s.name.lower() for s in report.recommended_swaps)
