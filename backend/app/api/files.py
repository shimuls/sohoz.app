from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse

from app.core.security import verify_signed_storage_key
from app.seller.storage import resolve_private_path

router = APIRouter(prefix="/files", tags=["files"])


@router.get("/private/{token:path}")
async def private_file(token: str) -> FileResponse:
    storage_key = verify_signed_storage_key(token)
    if storage_key is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Invalid or expired signed URL")
    path = resolve_private_path(storage_key)
    return FileResponse(path)
