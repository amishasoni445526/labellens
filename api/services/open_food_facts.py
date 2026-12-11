"""Open Food Facts lookup and normalization into LabelLens scan schema."""

import re
from typing import Any
import httpx
from fastapi import HTTPException, status

OPEN_FOOD_FACTS_URL = "https://world.openfoodfacts.org/api/v2/product/{code}.json"
BARCODE_PATTERN = re.compile(r"^\d{8,14}$")


def _split_ingredients(text: str) -> list[str]:
    if not text:
        return []
    items: list[str] = []
    current: list[str] = []
    depth = 0
    for ch in text:
        if ch in "([":
            depth += 1
            current.append(ch)
        elif ch in ")]" and depth > 0:
            depth -= 1
            current.append(ch)
        elif ch in ",;" and depth == 0:
            token = "".join(current).strip().rstrip(".")
            if token:
                items.append(token)
            current = []
        else:
            current.append(ch)
    tail = "".join(current).strip().rstrip(".")
    if tail:
        items.append(tail)
    return items[:120]


def _num(nutriments: dict[str, Any], key: str) -> float | None:
    val = nutriments.get(key)
    if val is None or val == "":
        return None
    try:
        parsed = float(val)
        return parsed if parsed >= 0 else None
    except (TypeError, ValueError):
        return None


def _extract_ingredients(product: dict[str, Any]) -> tuple[list[str], str]:
    """Extract ingredients from text fields, structured ingredients array, or tags."""
    raw = (product.get("ingredients_text_en") or product.get("ingredients_text") or "").strip()
    if not raw:
        for key, val in product.items():
            if key.startswith("ingredients_text_") and isinstance(val, str) and val.strip():
                raw = val.strip()
                break

    if raw:
        return _split_ingredients(raw), raw

    structured = product.get("ingredients")
    if isinstance(structured, list) and structured:
        names = [
            str(item.get("text")).strip()
            for item in structured
            if isinstance(item, dict) and item.get("text")
        ]
        if names:
            return names[:120], ", ".join(names[:120])

    tags = product.get("ingredients_tags")
    if isinstance(tags, list) and tags:
        cleaned = [
            re.sub(r"^[a-z]{2}:", "", str(tag)).replace("-", " ").strip()
            for tag in tags
            if isinstance(tag, str)
        ]
        cleaned = [c for c in cleaned if c]
        if cleaned:
            return cleaned[:120], ", ".join(cleaned[:120])

    return [], ""


def normalize_open_food_facts_product(code: str, data: dict[str, Any]) -> dict[str, Any]:
    """Normalize an Open Food Facts API v2 JSON response into ScanPage-compatible fields."""
    if data.get("status") != 1 or not isinstance(data.get("product"), dict):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Barcode {code} was not found in Open Food Facts. Try Photo OCR or manual entry.",
        )

    product = data["product"]
    name = (
        product.get("product_name_en")
        or product.get("product_name")
        or product.get("generic_name")
        or f"Product {code}"
    ).strip()
    brand = (product.get("brands") or "").split(",")[0].strip()
    full_name = f"{brand} {name}".strip() if brand and brand.lower() not in name.lower() else name

    serving_size = (product.get("serving_size") or "100g").strip()[:100]
    ingredients, ingredients_raw = _extract_ingredients(product)

    nutriments = product.get("nutriments") or {}
    sodium_g = _num(nutriments, "sodium_100g")
    sodium_mg = round(sodium_g * 1000.0, 2) if sodium_g is not None else None

    nutrition = {
        "energy_kcal": _num(nutriments, "energy-kcal_100g"),
        "energy_kj": _num(nutriments, "energy-kj_100g"),
        "sugars_g": _num(nutriments, "sugars_100g"),
        "saturated_fat_g": _num(nutriments, "saturated-fat_100g"),
        "trans_fat_g": _num(nutriments, "trans-fat_100g"),
        "sodium_mg": sodium_mg,
        "salt_g": _num(nutriments, "salt_100g"),
        "fibre_g": _num(nutriments, "fiber_100g"),
        "protein_g": _num(nutriments, "proteins_100g"),
        "basis": "per_100g",
    }

    has_100g = any(v is not None for k, v in nutrition.items() if k != "basis")
    if not has_100g:
        serving_sodium_g = _num(nutriments, "sodium_serving")
        serving_nutrition = {
            "energy_kcal": _num(nutriments, "energy-kcal_serving"),
            "energy_kj": _num(nutriments, "energy-kj_serving"),
            "sugars_g": _num(nutriments, "sugars_serving"),
            "saturated_fat_g": _num(nutriments, "saturated-fat_serving"),
            "trans_fat_g": _num(nutriments, "trans-fat_serving"),
            "sodium_mg": round(serving_sodium_g * 1000.0, 2) if serving_sodium_g is not None else None,
            "salt_g": _num(nutriments, "salt_serving"),
            "fibre_g": _num(nutriments, "fiber_serving"),
            "protein_g": _num(nutriments, "proteins_serving"),
            "basis": "per_serving",
        }
        if any(v is not None for k, v in serving_nutrition.items() if k != "basis"):
            nutrition = serving_nutrition

    has_nutrition = any(v is not None for k, v in nutrition.items() if k != "basis")
    has_ingredients = len(ingredients) > 0

    raw_text_lines = [
        f"Barcode: {code}",
        f"Product: {full_name}",
        f"Serving Size: {serving_size}",
    ]
    if ingredients_raw:
        raw_text_lines.append(f"Ingredients: {ingredients_raw}")
    if product.get("allergens_from_ingredients"):
        raw_text_lines.append(f"Allergens: {product['allergens_from_ingredients']}")

    return {
        "barcode": code,
        "product_name": full_name[:200],
        "serving_size": serving_size,
        "ingredients": ingredients,
        "nutrition": nutrition,
        "has_ingredients": has_ingredients,
        "has_nutrition": has_nutrition,
        "raw_text": "\n".join(raw_text_lines),
        "ocr_confidence": 100.0,
        "product_image_url": product.get("image_front_small_url") or product.get("image_url") or "",
        "source": "open_food_facts",
    }


async def lookup_barcode(code: str) -> dict[str, Any]:
    """Fetch product data from Open Food Facts API v2 by EAN/UPC barcode."""
    cleaned = code.strip()
    if not BARCODE_PATTERN.match(cleaned):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid barcode. Please enter 8 to 14 digits (EAN-8, UPC-A, or EAN-13).",
        )

    url = OPEN_FOOD_FACTS_URL.format(code=cleaned)
    headers = {"User-Agent": "LabelLens/1.0 (https://github.com/labellens)"}

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url, headers=headers)
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not reach Open Food Facts right now. Please try again or use Photo OCR.",
        ) from exc

    if resp.status_code == 404:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Barcode {cleaned} was not found in Open Food Facts.",
        )
    if resp.status_code >= 400:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Open Food Facts returned an unexpected error.",
        )

    return normalize_open_food_facts_product(cleaned, resp.json())
