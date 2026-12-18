"""Image validation and Vercel Blob upload service."""

from io import BytesIO
import os
import uuid
from fastapi import HTTPException, status
from PIL import Image, UnidentifiedImageError
from vercel.blob import sync as vercel_blob_sync

from api.config import get_settings

ALLOWED_FORMATS: dict[str, tuple[str, str]] = {
    "JPEG": ("image/jpeg", "jpg"),
    "PNG": ("image/png", "png"),
    "WEBP": ("image/webp", "webp"),
}


def validate_and_upload_image(image_bytes: bytes, filename: str | None = None) -> str:
    """Validate image size/format via Pillow and store in Vercel Blob (or local ref if unconfigured)."""
    settings = get_settings()
    if not image_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded image is empty.",
        )
    if len(image_bytes) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Image exceeds max allowed size of {settings.max_upload_bytes // (1024 * 1024)} MB.",
        )

    try:
        with Image.open(BytesIO(image_bytes)) as img:
            img.verify()
        with Image.open(BytesIO(image_bytes)) as img:
            fmt = (img.format or "").upper()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or corrupted image file. Please upload a JPEG, PNG, or WEBP image.",
        ) from exc

    if fmt not in ALLOWED_FORMATS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Unsupported image type. Allowed formats: JPEG, PNG, WEBP.",
        )

    content_type, ext = ALLOWED_FORMATS[fmt]
    safe_id = uuid.uuid4().hex
    blob_path = f"scans/{safe_id}.{ext}"

    has_blob_auth = bool(settings.blob_read_write_token or os.getenv("VERCEL_OIDC_TOKEN"))
    if has_blob_auth:
        result = vercel_blob_sync.put_blob(
            blob_path,
            image_bytes,
            access="public",
            content_type=content_type,
            add_random_suffix=True,
        )
        return result.url

    # Local dev / automated test fallback when BLOB_READ_WRITE_TOKEN is unset
    return f"local://{blob_path}"


def delete_blob_image(image_url: str) -> None:
    """Best-effort deletion of a stored Vercel Blob image when a scan is deleted."""
    if not image_url or not image_url.startswith("http"):
        return
    if "blob.vercel-storage.com" not in image_url:
        return
    settings = get_settings()
    has_blob_auth = bool(settings.blob_read_write_token or os.getenv("VERCEL_OIDC_TOKEN"))
    if not has_blob_auth:
        return
    try:
        if hasattr(vercel_blob_sync, "delete_blob"):
            vercel_blob_sync.delete_blob(image_url)
        elif hasattr(vercel_blob_sync, "delete"):
            vercel_blob_sync.delete(image_url)
    except Exception:
        # Don't fail scan deletion if blob cleanup fails
        pass
