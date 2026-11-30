import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.admin import router as admin_router
from app.api.auth import router as auth_router
from app.api.catalogue import router as catalogue_router
from app.api.files import router as files_router
from app.api.health import router as health_router
from app.api.listings import router as listings_router
from app.api.media import router as media_router
from app.api.sellers import router as sellers_router
from app.api.users import router as users_router
from app.bootstrap import bootstrap
from app.catalogue.service import CatalogueService
from app.core.config import settings
from app.core.db import SessionLocal

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await bootstrap()
    async with SessionLocal() as db:
        await CatalogueService(db).ensure_default_commission_plan()
    yield


app = FastAPI(
    title="SOHOZ.APP API",
    version="0.2.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(auth_router, prefix=settings.api_prefix)
app.include_router(users_router, prefix=settings.api_prefix)
app.include_router(sellers_router, prefix=settings.api_prefix)
app.include_router(admin_router, prefix=settings.api_prefix)
app.include_router(files_router, prefix=settings.api_prefix)
app.include_router(catalogue_router, prefix=settings.api_prefix)
app.include_router(listings_router, prefix=settings.api_prefix)
app.include_router(media_router, prefix=settings.api_prefix)


@app.get("/")
async def root() -> dict[str, str]:
    return {
        "service": "sohoz-api",
        "status": "ok",
        "docs": "/docs",
    }
