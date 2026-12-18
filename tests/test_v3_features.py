"""Tests for 35+ medical conditions, optional body metrics, Claim Buster, Weekly Digest,
expanded seed dictionary, CSV injection safety, repeat barcode lookup, and account export/delete."""

import json
from fastapi.testclient import TestClient

from api.models import User
from api.schemas import NutritionInput
from api.services.claim_buster import check_front_of_pack_claims
from api.services.health_advisor import generate_custom_health_report
from api.services.knowledge_seed import SEED_KNOWLEDGE, lookup_seed_knowledge
from api.services.scoring import calculate_nutrition_score, compute_daily_budget


def test_expanded_seed_knowledge_resolves_common_ins_and_indian_terms() -> None:
    assert len(SEED_KNOWLEDGE) >= 120
    assert lookup_seed_knowledge("Flavour Enhancer (INS 635)") is not None
    assert lookup_seed_knowledge("Ragi Flour") is not None
    assert lookup_seed_knowledge("E407") is not None


def test_optional_body_metrics_and_age_activity_budget() -> None:
    # No height/weight required
    b_minimal = compute_daily_budget(weight_kg=None, height_cm=None, gender="female", fitness_goal="general_wellness")
    assert b_minimal["calories_kcal"] > 0

    b_athlete = compute_daily_budget(weight_kg=75, height_cm=180, gender="male", age=22, activity_level="athlete", fitness_goal="muscle_gain_gym")
    b_sedentary = compute_daily_budget(weight_kg=75, height_cm=180, gender="male", age=55, activity_level="sedentary", fitness_goal="fat_loss")
    assert b_athlete["calories_kcal"] > b_sedentary["calories_kcal"]
    assert b_athlete["protein_g"] > b_sedentary["protein_g"]

    b_override = compute_daily_budget(daily_calorie_override=1850)
    assert b_override["calories_kcal"] == 1850


def test_expanded_medical_conditions_rules() -> None:
    # Gout + GERD + Pregnancy + Child + Levothyroxine
    u_gout = User(
        email="g@example.com", password_hash="x",
        medical_conditions_json=["Gout / High Uric Acid", "Acid Reflux / GERD", "IBS / Sensitive Gut"],
        medications="Levothyroxine",
    )
    score = calculate_nutrition_score(NutritionInput(energy_kcal=450, sugars_g=8.0, salt_g=1.2), "100g")
    rep = generate_custom_health_report(
        user=u_gout,
        product_name="Instant Spicy Noodles",
        ingredients=["Wheat Flour", "E635", "Garlic Powder", "Chilli Powder", "Soy Lecithin", "Sorbitol (E420)"],
        score_result=score,
        allergens=[],
    )
    joined = " ".join(rep.condition_impacts).lower()
    assert "gout" in joined or "purine" in joined
    assert "reflux" in joined
    assert "ibs" in joined or "fodmap" in joined
    assert "levothyroxine" in joined or "thyroid" in joined

    u_child = User(email="k@example.com", password_hash="x", medical_conditions_json=["Child / Toddler (2–12y)"])
    rep_child = generate_custom_health_report(
        user=u_child,
        product_name="Energy Fizzy Drink",
        ingredients=["Water", "Sugar", "Caffeine", "Tartrazine (E102)"],
        score_result=calculate_nutrition_score(NutritionInput(energy_kcal=45, sugars_g=15.0), "100ml", "beverage"),
        allergens=[],
    )
    assert rep_child.verdict == "Avoid"
    assert any("kids" in line.lower() for line in rep_child.condition_impacts)


def test_claim_buster_flags_misleading_claims() -> None:
    score = calculate_nutrition_score(
        NutritionInput(energy_kcal=460, sugars_g=14.0, protein_g=6.0, fibre_g=2.5, salt_g=1.5),
        "100g",
    )
    checks = check_front_of_pack_claims(
        claims=["No Added Sugar", "Multigrain", "High Protein", "Zero Trans Fat", "Low Sodium"],
        ingredients=["Refined Wheat Flour (Maida)", "Maltodextrin", "Partially Hydrogenated Oil", "Oats"],
        score_breakdown=score,
    )
    by_claim = {c["claim"]: c["status"] for c in checks}
    assert by_claim["No Added Sugar"] == "misleading"
    assert by_claim["Multigrain"] == "misleading"
    assert by_claim["High Protein"] == "misleading"
    assert by_claim["Zero Trans Fat"] == "misleading"
    assert by_claim["Low Sodium"] == "misleading"


def test_api_v3_optional_metrics_claims_weekly_csv_safety_and_account_lifecycle(client: TestClient) -> None:
    # Register WITHOUT height/weight (optional!)
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "v3user@example.com",
            "username": "v3_user",
            "password": "password123",
            "age": 28,
            "activity_level": "moderately_active",
            "preferred_language": "hinglish",
            "medications": "Levothyroxine",
            "medical_conditions": ["Acid Reflux / GERD", "Migraine / Headache Trigger"],
        },
    )
    assert reg.status_code == 201
    assert reg.json()["weight_kg"] is None
    assert reg.json()["age"] == 28
    assert reg.json()["preferred_language"] == "hinglish"

    # Scan with formula-like product name to verify CSV injection neutralization
    s_resp = client.post(
        "/api/scans",
        data={
            "payload": json.dumps(
                {
                    "product_name": "=SUM(1,1) Crackers",
                    "barcode": "8901234567890",
                    "raw_text": "Ingredients: Maida, Maltodextrin, Oats",
                    "ingredients": ["Maida", "Maltodextrin", "Oats"],
                    "nutrition": {"energy_kcal": 430, "sugars_g": 12.0, "protein_g": 6.0},
                }
            )
        },
    )
    assert s_resp.status_code == 201
    scan_id = s_resp.json()["id"]

    # Repeat-scan barcode lookup
    found = client.get("/api/scans?barcode=8901234567890").json()
    assert len(found) == 1 and found[0]["id"] == scan_id

    # Claim Buster endpoint
    claims = client.post(f"/api/scans/{scan_id}/claims", json={"claims": ["No Added Sugar", "Multigrain"]})
    assert claims.status_code == 200
    assert any(c["status"] == "misleading" for c in claims.json())

    # CSV neutralization
    csv_text = client.get("/api/scans/export/csv").text
    assert "'=SUM(1,1) Crackers" in csv_text

    # Weekly digest
    client.post("/api/log", json={"scan_id": scan_id, "product_name": "Crackers", "grams": 50})
    weekly = client.get("/api/log/summary/weekly")
    assert weekly.status_code == 200
    assert len(weekly.json()["days"]) == 7
    assert weekly.json()["total_scans_7d"] >= 1

    # Export & delete account
    exported = client.get("/api/auth/export")
    assert exported.status_code == 200
    assert exported.json()["profile"]["username"] == "v3_user"

    assert client.delete("/api/auth/me").status_code == 204
    assert client.get("/api/auth/me").status_code == 401
