"""FastAPI entrypoint for Vercel Python serverless functions."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.config import get_settings
from api.database import init_db, is_sqlite
from api.routers.auth import router as auth_router
from api.routers.barcode import router as barcode_router
from api.routers.health import router as health_router
from api.routers.ingredients import router as ingredients_router
from api.routers.intake import router as intake_router
from api.routers.ocr import router as ocr_router
from api.routers.scans import router as scans_router

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings.validate_production_secrets()
    if is_sqlite:
        init_db()
    yield


app = FastAPI(
    title="LabelLens API",
    version="0.2.0",
    description="Deterministic nutrition scoring, allergen & dietary checks, personalized health verdicts, daily intake tracking, and knowledge caching.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.frontend_origin,
        "http://localhost:5173",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(auth_router)
app.include_router(barcode_router)
app.include_router(ocr_router)
app.include_router(scans_router)
app.include_router(ingredients_router)
app.include_router(intake_router)
