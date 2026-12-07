"""Tests for ingredient seed lookup and Postgres knowledge cache."""

import json
from fastapi.testclient import TestClient


def test_seed_resolution_and_cache_upsert(client: TestClient) -> None:
    client.post("/api/auth/register", json={"email": "cache@example.com", "password": "password123"})

    payload = {
        "product_name": "Fruit Drink",
        "raw_text": "Ingredients: Water, Sugar, Acidity Regulator (INS 330), Monk Fruit Extract",
        "ocr_confidence": 88.0,
        "serving_size": "100ml",
        "ingredients": ["Water", "Sugar", "INS 330", "Monk Fruit Extract"],
        "nutrition": {"sugars_g": 8.0},
    }
    scan1 = client.post("/api/scans", data={"payload": json.dumps(payload)}).json()

    # Water, Sugar, INS 330 -> resolved from seed; Monk Fruit Extract -> unknown
    assert scan1["unknown_ingredients"] == ["Monk Fruit Extract"]
    by_raw = {item["raw_name"]: item for item in scan1["ingredients"]}
    assert by_raw["INS 330"]["source"] == "seed"
    assert "Citric Acid" in by_raw["INS 330"]["display_name"]
    assert by_raw["Monk Fruit Extract"]["known"] is False

    # Cache client-AI explanation for Monk Fruit Extract
    cache_resp = client.post(
        "/api/ingredients/cache",
        json=[
            {
                "raw_name": "Monk Fruit Extract",
                "display_name": "Monk Fruit Extract (Luo Han Guo)",
                "category": "natural sweetener",
                "explanation": "Zero-calorie natural sweetener extracted from monk fruit.",
                "health_concerns": "Generally recognized as safe.",
                "source": "client_ai",
            }
        ],
    )
    assert cache_resp.status_code == 200

    # Second scan with same unknown ingredient must hit DB cache with zero unknowns
    scan2 = client.post("/api/scans", data={"payload": json.dumps(payload)}).json()
    assert scan2["unknown_ingredients"] == []
    by_raw_2 = {item["raw_name"]: item for item in scan2["ingredients"]}
    assert by_raw_2["Monk Fruit Extract"]["known"] is True
    assert by_raw_2["Monk Fruit Extract"]["source"] == "client_ai"
