"""Integration tests for scan creation, Blob validation, user isolation, and comparison."""

from io import BytesIO
import json
from fastapi.testclient import TestClient
from PIL import Image


def _make_png_bytes(color: tuple[int, int, int] = (240, 240, 240)) -> bytes:
    img = Image.new("RGB", (120, 80), color=color)
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _register_and_login(client: TestClient, email: str) -> None:
    resp = client.post("/api/auth/register", json={"email": email, "password": "password123"})
    assert resp.status_code == 201


def test_scan_lifecycle_and_compare(client: TestClient) -> None:
    _register_and_login(client, "alice@example.com")

    payload_a = {
        "product_name": "Rolled Oats",
        "raw_text": "Ingredients: Whole Grain Oats. Energy 370 kcal, Sugar 1.2g, Fibre 10g, Protein 13.5g",
        "ocr_confidence": 91.5,
        "serving_size": "100g",
        "ingredients": ["Whole Grain Oats", "E300"],
        "nutrition": {
            "energy_kcal": 370,
            "sugars_g": 1.2,
            "saturated_fat_g": 1.1,
            "salt_g": 0.01,
            "fibre_g": 10.0,
            "protein_g": 13.5,
            "basis": "per_100g",
        },
    }
    resp_a = client.post(
        "/api/scans",
        data={"payload": json.dumps(payload_a)},
        files={"image": ("oats.png", _make_png_bytes(), "image/png")},
    )
    assert resp_a.status_code == 201
    data_a = resp_a.json()
    assert data_a["score_grade"] == "A"
    assert data_a["image_url"].startswith("local://scans/")
    assert "Informational only, not medical advice" in data_a["disclaimer"]

    payload_b = {
        "product_name": "Choco Wafer",
        "raw_text": "Ingredients: Wheat flour, Sugar, Palm oil, Whey, Soy lecithin",
        "ocr_confidence": 84.0,
        "serving_size": "100g",
        "ingredients": ["Wheat flour", "Sugar", "Palm oil", "Whey", "Soy lecithin"],
        "nutrition": {
            "energy_kcal": 520,
            "sugars_g": 34.0,
            "saturated_fat_g": 12.0,
            "sodium_mg": 320,
            "fibre_g": 2.0,
            "protein_g": 5.0,
            "basis": "per_100g",
        },
    }
    resp_b = client.post(
        "/api/scans",
        data={"payload": json.dumps(payload_b)},
        files={"image": ("wafer.png", _make_png_bytes(), "image/png")},
    )
    assert resp_b.status_code == 201
    data_b = resp_b.json()
    assert data_b["score_grade"] in ("D", "E")
    allergen_names = {a["allergen"] for a in data_b["allergens"]}
    assert {"Gluten / Wheat", "Milk", "Soy"}.issubset(allergen_names)

    # List history
    history = client.get("/api/scans")
    assert history.status_code == 200
    assert len(history.json()) == 2

    # Compare two scans
    cmp_resp = client.get(f"/api/scans/compare?ids={data_a['id']},{data_b['id']}")
    assert cmp_resp.status_code == 200
    assert len(cmp_resp.json()["scans"]) == 2

    # Another user cannot view Alice's scans
    client.post("/api/auth/logout")
    _register_and_login(client, "bob@example.com")
    assert client.get(f"/api/scans/{data_a['id']}").status_code == 404
    assert client.get("/api/scans").json() == []


def test_rejects_corrupted_image_upload(client: TestClient) -> None:
    _register_and_login(client, "charlie@example.com")
    payload = {
        "product_name": "Bad Image Test",
        "raw_text": "Ingredients: Water, Sugar",
        "ocr_confidence": 70.0,
        "serving_size": "100g",
        "ingredients": ["Water", "Sugar"],
        "nutrition": {"sugars_g": 10.0},
    }
    resp = client.post(
        "/api/scans",
        data={"payload": json.dumps(payload)},
        files={"image": ("fake.jpg", b"not-a-real-image", "image/jpeg")},
    )
    assert resp.status_code == 400
