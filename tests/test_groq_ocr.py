"""Tests for Groq Vision OCR and Groq ingredient explanation endpoints."""

from io import BytesIO
import json
from types import SimpleNamespace
from unittest.mock import patch
from fastapi.testclient import TestClient
from PIL import Image


def _make_png_bytes() -> bytes:
    img = Image.new("RGB", (100, 60), color=(255, 255, 255))
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_ocr_extract_returns_503_when_groq_key_unset(client: TestClient) -> None:
    client.post(
        "/api/auth/register",
        json={"email": "ocr@example.com", "username": "ocr_user", "password": "password123"},
    )
    resp = client.post(
        "/api/ocr/extract",
        files={"image": ("label.png", _make_png_bytes(), "image/png")},
    )
    assert resp.status_code == 503


def test_ocr_extract_parses_mocked_groq_vision_response(client: TestClient) -> None:
    client.post(
        "/api/auth/register",
        json={"email": "ocr2@example.com", "username": "ocr_user2", "password": "password123"},
    )

    mock_payload = {
        "product_name": "Bikaji Coated Peanuts",
        "serving_size": "30g",
        "ingredients": ["Peanuts", "Gram Flour", "Edible Vegetable Oil", "Salt"],
        "nutrition": {
            "basis": "per_100g",
            "energy_kcal": 545,
            "sugars_g": 12,
            "saturated_fat_g": 3,
            "trans_fat_g": 0,
            "sodium_mg": 753,
            "fibre_g": 9,
            "protein_g": 16,
        },
        "raw_text": "Nutrition Information Per 100g: Energy 545 kcal, Protein 16g",
        "confidence": 96,
        "unreadable_reason": None,
    }
    fake_completion = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(mock_payload)))]
    )

    with patch("api.services.groq_ocr.get_settings") as mock_settings, patch(
        "api.services.groq_ocr.Groq"
    ) as mock_groq:
        mock_settings.return_value.groq_api_key = "gsk_test_key"
        mock_settings.return_value.max_upload_bytes = 4 * 1024 * 1024
        mock_groq.return_value.chat.completions.create.return_value = fake_completion

        resp = client.post(
            "/api/ocr/extract",
            files={"image": ("label.png", _make_png_bytes(), "image/png")},
        )

    assert resp.status_code == 200
    data = resp.json()
    assert data["product_name"] == "Bikaji Coated Peanuts"
    assert data["nutrition"]["protein_g"] == 16.0
    assert data["source"] == "groq_vision"
