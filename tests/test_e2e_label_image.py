"""End-to-end happy path test using a real generated packaged food label PNG image."""

from io import BytesIO
import json
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw


def _render_sample_label_png() -> bytes:
    """Create a realistic packaged food label PNG with printed text."""
    img = Image.new("RGB", (800, 600), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    lines = [
        "NUTRITION FACTS - CRUNCHY OAT BAR",
        "Serving Size: 100g",
        "Energy: 420 kcal | Sugars: 18g | Saturated Fat: 3.5g",
        "Trans Fat: 0g | Sodium: 180 mg | Dietary Fibre: 6.5g | Protein: 9.0g",
        "Ingredients: Whole Grain Oats, Sugar, Almonds, Soy Lecithin (E322),",
        "Citric Acid (E330), Salt, Natural Honey Flavor",
    ]
    y = 40
    for line in lines:
        draw.text((30, y), line, fill=(20, 20, 20))
        y += 50

    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_e2e_real_label_image_happy_path(client: TestClient) -> None:
    # 1. Register user
    reg = client.post("/api/auth/register", json={"email": "e2e@example.com", "password": "password123"})
    assert reg.status_code == 201

    # 2. Upload real sample label PNG + extracted structured payload
    png_bytes = _render_sample_label_png()
    payload = {
        "product_name": "Crunchy Oat Bar",
        "raw_text": (
            "Serving Size: 100g\n"
            "Ingredients: Whole Grain Oats, Sugar, Almonds, Soy Lecithin (E322), Citric Acid (E330), Salt, Natural Honey Flavor\n"
            "Energy: 420 kcal, Sugars: 18g, Saturated Fat: 3.5g, Trans Fat: 0g, Sodium: 180 mg, Dietary Fibre: 6.5g, Protein: 9.0g"
        ),
        "ocr_confidence": 89.5,
        "serving_size": "100g",
        "ingredients": [
            "Whole Grain Oats",
            "Sugar",
            "Almonds",
            "Soy Lecithin (E322)",
            "Citric Acid (E330)",
            "Salt",
            "Natural Honey Flavor",
        ],
        "nutrition": {
            "energy_kcal": 420,
            "sugars_g": 18.0,
            "saturated_fat_g": 3.5,
            "trans_fat_g": 0.0,
            "sodium_mg": 180.0,
            "fibre_g": 6.5,
            "protein_g": 9.0,
            "basis": "per_100g",
        },
    }
    scan_resp = client.post(
        "/api/scans",
        data={"payload": json.dumps(payload)},
        files={"image": ("oat_bar_label.png", png_bytes, "image/png")},
    )
    assert scan_resp.status_code == 201
    scan = scan_resp.json()

    assert scan["product_name"] == "Crunchy Oat Bar"
    assert scan["score_grade"] in ("A", "B", "C", "D", "E")
    assert 0 <= scan["score_numeric"] <= 100
    assert scan["image_url"].startswith("local://scans/")

    # Allergen matcher catches Tree Nuts (Almonds), Soy (Soy Lecithin), Gluten/Wheat (Oats)
    allergens = {a["allergen"] for a in scan["allergens"]}
    assert {"Tree Nuts", "Soy", "Gluten / Wheat"}.issubset(allergens)

    # Known ingredients resolved from seed; 'Natural Honey Flavor' flagged for client AI
    assert "Natural Honey Flavor" in scan["unknown_ingredients"]

    # 3. Client AI caches explanation for 'Natural Honey Flavor'
    cache_resp = client.post(
        "/api/ingredients/cache",
        json=[
            {
                "raw_name": "Natural Honey Flavor",
                "display_name": "Natural Honey Flavoring",
                "category": "flavouring",
                "explanation": "Aromatic flavoring extracted from honey or natural sources.",
                "health_concerns": "Avoid for infants under 1 year if raw honey-derived.",
                "source": "client_ai",
            }
        ],
    )
    assert cache_resp.status_code == 200

    # 4. Reload scan and verify cached explanation is now served with 0 unknowns
    reloaded = client.get(f"/api/scans/{scan['id']}").json()
    assert reloaded["unknown_ingredients"] == []
