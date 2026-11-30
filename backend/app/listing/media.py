from __future__ import annotations

import re
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from app.core.config import settings

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_BYTES = 5 * 1024 * 1024


def _safe_name(filename: str) -> str:
    base = Path(filename).name
    return re.sub(r"[^a-zA-Z0-9._-]", "_", base)[:180]


async def store_listing_media(upload: UploadFile, *, listing_id: str) -> tuple[str, str, str]:
    content_type = upload.content_type or "application/octet-stream"
    if content_type not in ALLOWED_TYPES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Unsupported image type")
    data = await upload.read()
    if len(data) > MAX_BYTES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Image exceeds 5MB limit")
    # Never trust browser MIME alone — basic magic sniff
    if not (data.startswith(b"\xff\xd8") or data.startswith(b"\x89PNG") or data.startswith(b"RIFF")):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "File content is not a valid image")

    original = _safe_name(upload.filename or "image.bin")
    storage_key = f"listings/{listing_id}/{uuid.uuid4()}_{original}"
    path = Path(settings.media_storage_dir) / storage_key
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return storage_key, content_type, original


def media_public_url(storage_key: str) -> str:
    return f"{settings.api_prefix}/media/{storage_key}"


def resolve_media_path(storage_key: str) -> Path:
    root = Path(settings.media_storage_dir).resolve()
    path = (root / storage_key).resolve()
    if not str(path).startswith(str(root)):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid media key")
    if not path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Media not found")
    return path
