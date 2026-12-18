"""GroqCloud Vision OCR (Llama 4 Scout) and fast ingredient explanation service."""

import base64
from io import BytesIO
import json
import logging
from typing import Any
from fastapi import HTTPException, status
from groq import Groq
from PIL import Image, ImageOps, UnidentifiedImageError

from api.config import get_settings

logger = logging.getLogger(__name__)

GROQ_VISION_MODEL = "qwen/qwen3.8-27b"
GROQ_TEXT_MODEL = "openai/gpt-oss-20b"

ALLOWED_IMAGE_MIME = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
}


def _to_float_or_none(val: Any) -> float | None:
    if val is None or val == "":
        return None
    try:
        parsed = float(val)
        return parsed if parsed >= 0 else None
    except (TypeError, ValueError):
        return None


def extract_label_with_groq(image_bytes: bytes) -> dict[str, Any]:
    """
    Use Groq Llama 4 Scout Vision to extract structured food label data
    (ingredients, per-100g nutrition, serving size, confidence) from an image.
    """
    settings = get_settings()
    if not settings.groq_api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GROQ_API_KEY is not configured; falling back to browser OCR.",
        )
    if not image_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded image is empty.")
    if len(image_bytes) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Image exceeds maximum 4 MB limit.",
        )

    try:
        with Image.open(BytesIO(image_bytes)) as img:
            fmt = (img.format or "").upper()
            transposed = ImageOps.exif_transpose(img)
            if transposed is not img and fmt in ALLOWED_IMAGE_MIME:
                out_buf = BytesIO()
                transposed.convert("RGB").save(out_buf, format="JPEG", quality=88) if fmt == "JPEG" else transposed.save(out_buf, format=fmt)
                image_bytes = out_buf.getvalue()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid image file.") from exc

    mime = ALLOWED_IMAGE_MIME.get(fmt)
    if not mime:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Unsupported image format. Please upload JPEG, PNG, or WEBP.",
        )

    b64 = base64.b64encode(image_bytes).decode("ascii")
    prompt = (
        "Read this packaged food label image carefully (even if multi-column or white text on colored wrapper). "
        "Return ONLY valid JSON with these exact keys:\n"
        "{\n"
        '  "product_name": string (best guess or "Packaged Food Product"),\n'
        '  "serving_size": string (e.g. "30g" or "100g"),\n'
        '  "ingredients": array of strings (each ingredient in order),\n'
        '  "nutrition": {\n'
        '    "basis": "per_100g" or "per_serving",\n'
        '    "energy_kcal": number or null,\n'
        '    "energy_kj": number or null,\n'
        '    "sugars_g": number or null,\n'
        '    "saturated_fat_g": number or null,\n'
        '    "trans_fat_g": number or null,\n'
        '    "sodium_mg": number or null,\n'
        '    "salt_g": number or null,\n'
        '    "fibre_g": number or null,\n'
        '    "protein_g": number or null\n'
        "  },\n"
        '  "raw_text": string (clean transcript of visible label text),\n'
        '  "confidence": number (0 to 100),\n'
        '  "unreadable_reason": string or null\n'
        "}\n"
        "Prefer the 'Per 100 g' column for nutrition if both Per 100 g and Per Serve exist."
    )

    try:
        client = Groq(api_key=settings.groq_api_key, timeout=18.0)
        completion = client.chat.completions.create(
            model=GROQ_VISION_MODEL,
            temperature=0.0,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
                    ],
                }
            ],
        )
        content = completion.choices[0].message.content or "{}"
        parsed = json.loads(content)
    except Exception as exc:
        logger.warning("Groq Vision OCR failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Groq Vision OCR failed. Falling back to browser OCR or manual edit.",
        ) from exc

    nut = parsed.get("nutrition") or {}
    basis = nut.get("basis") if nut.get("basis") in ("per_100g", "per_serving") else "per_100g"
    confidence = float(parsed.get("confidence") or 0.0)
    confidence = max(0.0, min(100.0, confidence))
    raw_text = str(parsed.get("raw_text") or "").strip()

    return {
        "product_name": str(parsed.get("product_name") or "Packaged Food Product").strip()[:200],
        "serving_size": str(parsed.get("serving_size") or "100g").strip()[:100],
        "ingredients": [str(i).strip() for i in (parsed.get("ingredients") or []) if str(i).strip()][:120],
        "nutrition": {
            "basis": basis,
            "energy_kcal": _to_float_or_none(nut.get("energy_kcal")),
            "energy_kj": _to_float_or_none(nut.get("energy_kj")),
            "sugars_g": _to_float_or_none(nut.get("sugars_g")),
            "saturated_fat_g": _to_float_or_none(nut.get("saturated_fat_g")),
            "trans_fat_g": _to_float_or_none(nut.get("trans_fat_g")),
            "sodium_mg": _to_float_or_none(nut.get("sodium_mg")),
            "salt_g": _to_float_or_none(nut.get("salt_g")),
            "fibre_g": _to_float_or_none(nut.get("fibre_g")),
            "protein_g": _to_float_or_none(nut.get("protein_g")),
        },
        "raw_text": raw_text,
        "confidence": round(confidence, 1),
        "is_low_confidence": confidence < 45 or len(raw_text) < 15,
        "unreadable_reason": parsed.get("unreadable_reason"),
        "source": "groq_vision",
    }


def explain_ingredients_with_groq(unknown_names: list[str]) -> list[dict[str, str]]:
    """Use Groq fast text model to explain unknown food ingredients in plain language."""
    settings = get_settings()
    if not settings.groq_api_key or not unknown_names:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GROQ_API_KEY is not configured.",
        )

    cleaned = [n.strip() for n in unknown_names if n.strip()][:25]
    prompt = (
        "Explain each packaged food ingredient below in plain language. "
        'Return ONLY valid JSON: {"items": [{"raw_name": "...", "display_name": "...", '
        '"category": "preservative|sweetener|colour|emulsifier|thickener|flavouring|grain|fat|ingredient", '
        '"explanation": "1-2 clear sentences", "health_concerns": "short plain note"}]}.\n'
        f"Ingredients: {json.dumps(cleaned)}"
    )

    try:
        client = Groq(api_key=settings.groq_api_key, timeout=12.0)
        completion = client.chat.completions.create(
            model=GROQ_TEXT_MODEL,
            temperature=0.1,
            response_format={"type": "json_object"},
            messages=[{"role": "user", "content": prompt}],
        )
        data = json.loads(completion.choices[0].message.content or "{}")
        items = data.get("items") or []
    except Exception as exc:
        logger.warning("Groq ingredient explanation failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Groq ingredient explanation failed.",
        ) from exc

    results: list[dict[str, str]] = []
    for entry in items:
        raw_name = str(entry.get("raw_name") or "").strip()
        if not raw_name:
            continue
        results.append(
            {
                "raw_name": raw_name[:255],
                "display_name": str(entry.get("display_name") or raw_name)[:255],
                "category": str(entry.get("category") or "ingredient")[:80],
                "explanation": str(entry.get("explanation") or "Food formulation ingredient.")[:2000],
                "health_concerns": str(entry.get("health_concerns") or "None commonly reported.")[:1000],
                "source": "groq_ai",
            }
        )
    return results
