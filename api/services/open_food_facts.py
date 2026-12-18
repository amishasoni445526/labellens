"""Open Food Facts lookup, rich metadata extraction, name search, and healthier alternatives."""

import re
from typing import Any
import httpx
from fastapi import HTTPException, status

OPEN_FOOD_FACTS_URL = "https://world.openfoodfacts.org/api/v2/product/{code}.json"
OPEN_FOOD_FACTS_SEARCH_URL = "https://world.openfoodfacts.org/cgi/search.pl"
OPEN_FOOD_FACTS_V2_SEARCH_URL = "https://world.openfoodfacts.org/api/v2/search"
BARCODE_PATTERN = re.compile(r"^\d{8,14}$")
USER_AGENT = "LabelLens/2.0 (https://github.com/amishasoni445526/labellens)"

_shared_client: httpx.AsyncClient | None = None


def _get_client(timeout: float = 10.0) -> httpx.AsyncClient:
    """Reuse a single pooled httpx.AsyncClient across requests to avoid repeat DNS/TLS handshakes."""
    global _shared_client
    if _shared_client is None or _shared_client.is_closed:
        _shared_client = httpx.AsyncClient(
            timeout=timeout,
            headers={"User-Agent": USER_AGENT},
            limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
        )
    return _shared_client


async def close_off_client() -> None:
    global _shared_client
    if _shared_client is not None and not _shared_client.is_closed:
        await _shared_client.aclose()
        _shared_client = None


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


def _infer_product_category(product: dict[str, Any]) -> str:
    cats = " ".join(str(c).lower() for c in (product.get("categories_tags") or []))
    if any(k in cats for k in ("beverage", "drink", "juice", "soda", "soft-drink", "tea", "coffee", "water", "smoothie")):
        return "beverage"
    if any(k in cats for k in ("oil", "butter", "margarine", "ghee", "cheese")):
        return "oil_or_cheese"
    return "general"


def _extract_off_meta(product: dict[str, Any]) -> dict[str, Any]:
    nova = product.get("nova_group")
    try:
        nova_int = int(nova) if nova in (1, 2, 3, 4, "1", "2", "3", "4") else None
    except (TypeError, ValueError):
        nova_int = None

    nutriscore = str(product.get("nutriscore_grade") or "").upper()
    if nutriscore not in ("A", "B", "C", "D", "E"):
        nutriscore = ""

    ecoscore = str(product.get("ecoscore_grade") or "").upper()
    if ecoscore not in ("A", "B", "C", "D", "E"):
        ecoscore = ""

    analysis_tags = [str(t) for t in (product.get("ingredients_analysis_tags") or []) if isinstance(t, str)]
    additives_tags = [
        re.sub(r"^[a-z]{2}:", "", str(t)).upper()
        for t in (product.get("additives_tags") or [])
        if isinstance(t, str)
    ][:30]
    categories_tags = [str(c) for c in (product.get("categories_tags") or []) if isinstance(c, str)][:12]

    return {
        "barcode": str(product.get("code") or ""),
        "nova_group": nova_int,
        "off_nutriscore_grade": nutriscore or None,
        "ecoscore_grade": ecoscore or None,
        "ingredients_analysis_tags": analysis_tags,
        "additives": additives_tags,
        "categories_tags": categories_tags,
        "brands": (product.get("brands") or "").split(",")[0].strip(),
        "quantity": str(product.get("quantity") or "").strip(),
    }


def normalize_open_food_facts_product(code: str, data: dict[str, Any]) -> dict[str, Any]:
    """Normalize an Open Food Facts API v2 JSON response into LabelLens-compatible fields."""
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
    off_meta = _extract_off_meta({**product, "code": code})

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
        "product_category": _infer_product_category(product),
        "ingredients": ingredients,
        "nutrition": nutrition,
        "has_ingredients": has_ingredients,
        "has_nutrition": has_nutrition,
        "off_meta": off_meta,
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

    try:
        client = _get_client(timeout=10.0)
        resp = await client.get(url)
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


async def search_products_by_name(query: str, limit: int = 10) -> list[dict[str, Any]]:
    """Search Open Food Facts products by name so users don't need a physical barcode."""
    cleaned = query.strip()
    if len(cleaned) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Enter at least 2 characters to search products.",
        )
    params = {
        "search_terms": cleaned,
        "search_simple": 1,
        "action": "process",
        "json": 1,
        "page_size": max(1, min(limit, 20)),
        "fields": "code,product_name,product_name_en,brands,image_front_small_url,nutriscore_grade,nova_group,quantity",
    }
    try:
        client = _get_client(timeout=10.0)
        resp = await client.get(OPEN_FOOD_FACTS_SEARCH_URL, params=params)
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not reach Open Food Facts search right now.",
        ) from exc

    if resp.status_code >= 400:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Open Food Facts search returned an unexpected error.",
        )

    data = resp.json()
    results: list[dict[str, Any]] = []
    for p in data.get("products") or []:
        code = str(p.get("code") or "").strip()
        if not BARCODE_PATTERN.match(code):
            continue
        name = (p.get("product_name_en") or p.get("product_name") or "").strip()
        if not name:
            continue
        brand = (p.get("brands") or "").split(",")[0].strip()
        full_name = f"{brand} {name}".strip() if brand and brand.lower() not in name.lower() else name
        grade = str(p.get("nutriscore_grade") or "").upper()
        results.append(
            {
                "barcode": code,
                "product_name": full_name[:180],
                "brand": brand,
                "quantity": str(p.get("quantity") or ""),
                "image_url": p.get("image_front_small_url") or "",
                "nutriscore_grade": grade if grade in ("A", "B", "C", "D", "E") else None,
                "nova_group": p.get("nova_group") if p.get("nova_group") in (1, 2, 3, 4) else None,
            }
        )
    return results


async def find_better_alternatives(
    categories_tags: list[str] | None = None,
    product_name: str = "",
    exclude_barcode: str = "",
    limit: int = 4,
) -> list[dict[str, Any]]:
    """Query Open Food Facts for higher-scoring (Nutri-Score A/B) alternatives in the same category."""
    tag = ""
    if categories_tags:
        filtered = [t for t in categories_tags if t.startswith("en:") and t not in ("en:foods", "en:beverages", "en:plant-based-foods")]
        if filtered:
            tag = filtered[-1]

    try:
        client = _get_client(timeout=8.0)
        if tag:
            params = {
                "categories_tags_en": tag.replace("en:", ""),
                "nutrition_grades_tags": "a,b",
                "sort_by": "popularity_key",
                "page_size": 16,
                "fields": "code,product_name,product_name_en,brands,image_front_small_url,nutriscore_grade,nova_group,nutriments,allergens_tags,ingredients_analysis_tags",
            }
            resp = await client.get(OPEN_FOOD_FACTS_V2_SEARCH_URL, params=params)
        elif product_name.strip():
            keyword = " ".join(product_name.strip().split()[:2])
            params = {
                "search_terms": keyword,
                "search_simple": 1,
                "action": "process",
                "json": 1,
                "page_size": 16,
                "fields": "code,product_name,product_name_en,brands,image_front_small_url,nutriscore_grade,nova_group,nutriments,allergens_tags,ingredients_analysis_tags",
            }
            resp = await client.get(OPEN_FOOD_FACTS_SEARCH_URL, params=params)
        else:
            return []
    except httpx.HTTPError:
        return []

    if resp.status_code >= 400:
        return []

    products = (resp.json() or {}).get("products") or []
    alternatives: list[dict[str, Any]] = []
    seen: set[str] = {exclude_barcode} if exclude_barcode else set()

    for p in products:
        code = str(p.get("code") or "").strip()
        if not code or code in seen or not BARCODE_PATTERN.match(code):
            continue
        grade = str(p.get("nutriscore_grade") or "").upper()
        if grade not in ("A", "B"):
            continue
        name = (p.get("product_name_en") or p.get("product_name") or "").strip()
        if not name:
            continue
        seen.add(code)
        brand = (p.get("brands") or "").split(",")[0].strip()
        nut = p.get("nutriments") or {}
        alternatives.append(
            {
                "barcode": code,
                "product_name": (f"{brand} {name}".strip() if brand and brand.lower() not in name.lower() else name)[:180],
                "image_url": p.get("image_front_small_url") or "",
                "nutriscore_grade": grade,
                "nova_group": p.get("nova_group") if p.get("nova_group") in (1, 2, 3, 4) else None,
                "sugars_100g": _num(nut, "sugars_100g"),
                "protein_100g": _num(nut, "proteins_100g"),
                "allergens_tags": [str(t).lower() for t in (p.get("allergens_tags") or [])],
                "ingredients_analysis_tags": [str(t).lower() for t in (p.get("ingredients_analysis_tags") or [])],
            }
        )
        if len(alternatives) >= limit:
            break

    return alternatives
