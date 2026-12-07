"""FastAPI entrypoint for Vercel Python serverless functions."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.config import get_settings
from api.routers.health import router as health_router

settings = get_settings()

app = FastAPI(
    title="AI Product Label Analyzer API",
    version="0.1.0",
    description="Deterministic nutrition scoring, allergen detection, scan history, and knowledge caching.",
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
