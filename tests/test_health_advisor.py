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
