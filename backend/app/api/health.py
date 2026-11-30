from fastapi import APIRouter, Response
from redis.asyncio import from_url as redis_from_url
from sqlalchemy import text

from app.core.config import settings
from app.core.db import engine
from app.search.factory import get_search_port

router = APIRouter(tags=["health"])


@router.get("/health")
async def health(response: Response) -> dict:
    checks: dict[str, str] = {"api": "ok"}

    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        checks["mysql"] = "ok"
    except Exception as exc:  # noqa: BLE001 — surface dependency status in smoke checks
        checks["mysql"] = f"error: {exc.__class__.__name__}"

    try:
        client = redis_from_url(settings.redis_url)
        try:
            pong = await client.ping()
            checks["redis"] = "ok" if pong else "error"
        finally:
            await client.aclose()
    except Exception as exc:  # noqa: BLE001
        checks["redis"] = f"error: {exc.__class__.__name__}"

    search = get_search_port()
    checks["search"] = search.backend_name

    critical = {k: v for k, v in checks.items() if k != "search"}
    status = "ok" if all(v == "ok" for v in critical.values()) else "degraded"
    if status != "ok":
        response.status_code = 503
    return {"status": status, "checks": checks}
