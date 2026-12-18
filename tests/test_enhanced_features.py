"""Integration tests for guest quick scan, edit/re-analyze, filters, family profiles, Q&A, CSV & daily log."""

import json
from fastapi.testclient import TestClient


def _register_and_login(client: TestClient, email: str = "enhanced@example.com") -> None:
    resp = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "username": email.split("@")[0].replace(".", "_"),
            "password": "password123",
            "weight_kg": 70,
            "height_cm": 175,
            "fitness_goal": "muscle_gain_gym",
            "dietary_preferences": ["vegetarian"],
            "custom_avoid_ingredients": ["msg"],
        },
    )
    assert resp.status_code == 201


def _create_scan(client: TestClient, name: str, ingredients: list[str], nutrition: dict, category: str = "general") -> dict:
    payload = {
        "product_name": name,
        "product_category": category,
        "raw_text": f"Product: {name}\nIngredients: {', '.join(ingredients)}",
        "ocr_confidence": 95.0,
        "serving_size": "100g",
        "ingredients": ingredients,
        "nutrition": nutrition,
    }
    resp = client.post("/api/scans", data={"payload": json.dumps(payload)})
    assert resp.status_code == 201
    return resp.json()


def test_guest_quick_scan_requires_no_auth(client: TestClient) -> None:
    resp = client.post(
        "/api/scans/quick",
        json={
            "product_name": "Quick Oats",
            "raw_text": "Ingredients: Whole Grain Oats",
            "ingredients": ["Whole Grain Oats"],
            "nutrition": {"energy_kcal": 370, "sugars_g": 1.0, "protein_g": 13.0, "fibre_g": 10.0},
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == "guest-preview"
    assert data["score_grade"] == "A"


def test_family_profiles_edit_filter_compare_ask_csv_and_daily_log(client: TestClient) -> None:
    _register_and_login(client)

    # Add a family profile (Celiac)
    fp_resp = client.post(
        "/api/auth/family-profiles",
        json={
            "name": "Mom",
            "relationship_label": "Mother",
            "medical_conditions": ["Celiac / Gluten Intolerance"],
        },
    )
    assert fp_resp.status_code == 201
    fp_id = fp_resp.json()["id"]

    s1 = _create_scan(
        client,
        "Oat Protein Bar",
        ["Oats", "Whey Protein", "Honey"],
        {"energy_kcal": 360, "sugars_g": 6.0, "protein_g": 22.0, "fibre_g": 6.0, "salt_g": 0.2},
    )
    s2 = _create_scan(
        client,
        "Spicy Noodles",
        ["Wheat Flour", "Palm Oil", "MSG"],
        {"energy_kcal": 480, "sugars_g": 2.0, "saturated_fat_g": 8.0, "sodium_mg": 1200, "protein_g": 8.0},
    )
    s3 = _create_scan(
        client,
        "Zero Sugar Drink",
        ["Water", "Citric Acid"],
        {"energy_kcal": 0, "sugars_g": 0.0, "salt_g": 0.0},
        category="beverage",
    )

    # Custom avoid 'msg' flags Avoid on s2
    assert s2["health_report"]["verdict"] == "Avoid"
    # Family verdict flags Mom Avoid on wheat noodles
    assert any(fv["name"] == "Mom" and fv["verdict"] == "Avoid" for fv in s2["family_verdicts"])

    # Edit / favorite / tag / re-analyze
    patch_resp = client.patch(
        f"/api/scans/{s1['id']}",
        json={"is_favorite": True, "tags": ["Post-Workout", "Snacks"], "reanalyze_health": True},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["is_favorite"] is True
    assert "Post-Workout" in patch_resp.json()["tags"]

    # Search & filter
    favs = client.get("/api/scans?favorites_only=true").json()
    assert len(favs) == 1 and favs[0]["id"] == s1["id"]

    filtered = client.get("/api/scans?q=noodles&verdict=Avoid").json()
    assert len(filtered) == 1 and filtered[0]["id"] == s2["id"]

    # 3-way compare
    cmp_resp = client.get(f"/api/scans/compare?ids={s1['id']},{s2['id']},{s3['id']}")
    assert cmp_resp.status_code == 200
    assert len(cmp_resp.json()["scans"]) == 3

    # Ask AI deterministic fallback
    ask_resp = client.post(
        f"/api/scans/{s1['id']}/ask",
        json={"question": "Is this good after gym?"},
    )
    assert ask_resp.status_code == 200
    assert ask_resp.json()["answer"]

    # CSV export
    csv_resp = client.get("/api/scans/export/csv")
    assert csv_resp.status_code == 200
    assert "Oat Protein Bar" in csv_resp.text

    # Daily intake log auto-scales per-100g macros from scan_id
    log_resp = client.post(
        "/api/log",
        json={"scan_id": s1["id"], "product_name": "Oat Protein Bar", "grams": 50},
    )
    assert log_resp.status_code == 201
    entry = log_resp.json()
    assert entry["protein_g"] == 11.0

    day_resp = client.get("/api/log")
    assert day_resp.status_code == 200
    assert day_resp.json()["totals"]["protein_g"] == 11.0
    assert day_resp.json()["budget"]["protein_g"] > 0

    assert client.delete(f"/api/log/{entry['id']}").status_code == 204
    assert client.delete(f"/api/auth/family-profiles/{fp_id}").status_code == 204


def test_scan_personalized_toggle_off_and_on(client: TestClient) -> None:
    _register_and_login(client, email="toggle_api@example.com")
    s_off = client.post(
        "/api/scans",
        data={
            "payload": json.dumps(
                {
                    "product_name": "MSG Noodles",
                    "raw_text": "Ingredients: Noodles, MSG",
                    "serving_size": "100g",
                    "ingredients": ["Noodles", "MSG"],
                    "nutrition": {"energy_kcal": 250, "sugars_g": 1.0, "protein_g": 7.0, "salt_g": 0.2},
                    "use_personalized_health": False,
                }
            )
        },
    )
    assert s_off.status_code == 201
    data_off = s_off.json()
    assert data_off["health_report"]["is_personalized"] is False
    assert data_off["health_report"]["verdict"] != "Avoid"

    # Toggle personalized ON via PATCH
    s_on = client.patch(f"/api/scans/{data_off['id']}", json={"use_personalized_health": True})
    assert s_on.status_code == 200
    assert s_on.json()["health_report"]["is_personalized"] is True
    assert s_on.json()["health_report"]["verdict"] == "Avoid"
