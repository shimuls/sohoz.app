from fastapi import APIRouter
from fastapi.responses import FileResponse

from app.listing.media import resolve_media_path

router = APIRouter(prefix="/media", tags=["media"])


@router.get("/{storage_key:path}")
async def get_media(storage_key: str) -> FileResponse:
    path = resolve_media_path(storage_key)
    return FileResponse(path)
