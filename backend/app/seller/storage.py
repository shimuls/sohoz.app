"""Private document storage. Local filesystem for Stage 1; S3 adapter later."""

from __future__ import annotations

import re
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from app.core.config import settings
from app.core.security import sign_storage_key, signed_url_expiry

ALLOWED_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/png",
    "image/webp",
}
MAX_BYTES = 5 * 1024 * 1024


def _safe_name(filename: str) -> str:
    base = Path(filename).name
    return re.sub(r"[^a-zA-Z0-9._-]", "_", base)[:180]


async def store_private_document(upload: UploadFile, *, owner_id: str) -> tuple[str, str, str]:
    content_type = upload.content_type or "application/octet-stream"
    if content_type not in ALLOWED_TYPES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Unsupported document type")

    data = await upload.read()
    if len(data) > MAX_BYTES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Document exceeds 5MB limit")

    original = _safe_name(upload.filename or "document.bin")
    storage_key = f"seller/{owner_id}/{uuid.uuid4()}_{original}"
    path = Path(settings.private_storage_dir) / storage_key
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return storage_key, content_type, original


def build_signed_url(storage_key: str) -> str:
    token = sign_storage_key(storage_key, signed_url_expiry())
    return f"{settings.api_prefix}/files/private/{token}"


def resolve_private_path(storage_key: str) -> Path:
    root = Path(settings.private_storage_dir).resolve()
    path = (root / storage_key).resolve()
    if not str(path).startswith(str(root)):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid storage key")
    if not path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "File not found")
    return path
