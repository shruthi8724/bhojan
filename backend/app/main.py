from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.router import api_router
from app.core.config import settings
from app.core.database import SessionLocal, check_pgvector_available, get_db
from app.services.seed_data import seed_culinary_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure curated Indian culinary dataset is seeded on startup if tables exist
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
            seed_culinary_database(db)
    except Exception:
        # Tables may not be migrated yet during Alembic CLI invocation
        pass
    yield


app = FastAPI(
    title=f"{settings.APP_NAME} — Powered by {settings.ASSISTANT_NAME}",
    description=(
        f"{settings.APP_NAME}: {settings.APP_TAGLINE} "
        "An AI-powered Intelligent Kitchen Operating System featuring the Household Digital Kitchen Twin, "
        "Kitchen Decision Engine, Smart Pantry, Food Waste Prevention Engine, and AMMU conversational assistant."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/", tags=["Health"])
def root() -> dict:
    return {
        "application": settings.APP_NAME,
        "tagline": settings.APP_TAGLINE,
        "assistant": settings.ASSISTANT_NAME,
        "docs_url": "/docs",
        "api_prefix": "/api/v1",
    }


@app.get("/health", tags=["Health"])
def health_check(db: Session = Depends(get_db)) -> dict:
    db.execute(text("SELECT 1"))
    return {
        "status": "healthy",
        "application": settings.APP_NAME,
        "assistant": settings.ASSISTANT_NAME,
        "database": "postgresql_connected",
        "pgvector_active": check_pgvector_available(db),
        "ai_provider": settings.LLM_PROVIDER if settings.ai_enabled else "deterministic_fallback",
        "ai_enabled": settings.ai_enabled,
    }
