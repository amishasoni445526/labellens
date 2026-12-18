"""Tests for Open Food Facts barcode lookup and normalization."""

from fastapi.testclient import TestClient

from api.services.open_food_facts import normalize_open_food_facts_product


def test_normalize_open_food_facts_payload() -> None:
    sample_off = {
        "status": 1,
        "product": {
            "product_name_en": "Nutella",
            "brands": "Ferrero",
            "serving_size": "15g",
            "ingredients_text_en": "Sugar, Palm Oil, Hazelnuts (13%), Skim Milk Powder (8.7%), Fat-Reduced Cocoa, Soy Lecithin, Vanillin",
            "nutriments": {
                "energy-kcal_100g": 539,
                "sugars_100g": 56.3,
                "saturated-fat_100g": 10.6,
                "sodium_100g": 0.042,
                "fiber_100g": 3.4,
                "proteins_100g": 6.3,
            },
        },
    }
    normalized = normalize_open_food_facts_product("3017620422003", sample_off)
    assert normalized["product_name"] == "Ferrero Nutella"
    assert normalized["serving_size"] == "15g"
    assert normalized["nutrition"]["energy_kcal"] == 539.0
    assert normalized["nutrition"]["sugars_g"] == 56.3
    assert normalized["nutrition"]["sodium_mg"] == 42.0
    assert normalized["has_ingredients"] is True
    assert normalized["has_nutrition"] is True
    assert "Hazelnuts (13%)" in normalized["ingredients"]


def test_stub_open_food_facts_product_flags_missing_data() -> None:
    stub = {
        "status": 1,
        "product": {
            "product_name": "New",
            "nutriments": {},
        },
    }
    normalized = normalize_open_food_facts_product("8904063200105", stub)
    assert normalized["has_ingredients"] is False
    assert normalized["has_nutrition"] is False


def test_barcode_endpoint_validates_format_for_guest_and_auth(client: TestClient) -> None:
    # Guest quick scan validation works without login
    bad_guest = client.get("/api/barcode/not-a-barcode")
    assert bad_guest.status_code == 400

    client.post("/api/auth/register", json={"email": "barcode@example.com", "password": "password123"})
    bad = client.get("/api/barcode/not-a-barcode")
    assert bad.status_code == 400


def test_normalize_extracts_rich_off_metadata() -> None:
    payload = {
        "status": 1,
        "product": {
            "product_name": "Orange Soda",
            "categories_tags": ["en:beverages", "en:carbonated-drinks"],
            "nova_group": 4,
            "nutriscore_grade": "e",
            "ecoscore_grade": "c",
            "ingredients_analysis_tags": ["en:vegan", "en:palm-oil-free"],
            "additives_tags": ["en:e211"],
            "nutriments": {"energy-kcal_100g": 42, "sugars_100g": 10.6},
        },
    }
    res = normalize_open_food_facts_product("12345678", payload)
    assert res["product_category"] == "beverage"
    assert res["off_meta"]["nova_group"] == 4
    assert res["off_meta"]["ecoscore_grade"] == "C"
    assert "E211" in res["off_meta"]["additives"]
