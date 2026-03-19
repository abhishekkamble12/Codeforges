"""FastAPI application entry point with CORS, lifespan events, and route registration."""

import sys
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

sys.path.insert(0, str(Path(__file__).resolve().parent))

from core.config import get_settings
from core.logging import setup_logging, get_logger
from core.exceptions import (
    OnboardingBaseError,
    GroundingError,
    SessionNotFoundError,
    FileValidationError,
)
from api.middleware import RequestIdMiddleware, TimingMiddleware, RateLimitMiddleware
from api.routes import health, upload, analyze, pathway

logger = get_logger("main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle events."""
    setup_logging()
    settings = get_settings()
    logger.info(f"Starting Adaptive Onboarding Engine (env={settings.APP_ENV})")

    try:
        from services.qdrant_service import init_collections
        await init_collections()
        logger.info("Qdrant collections initialized")
    except Exception as exc:
        logger.warning(f"Qdrant init skipped (not critical for startup): {exc}")

    try:
        from services.onet_service import populate_qdrant_taxonomy
        count = await populate_qdrant_taxonomy()
        logger.info(f"O*NET taxonomy populated: {count} skills")
    except Exception as exc:
        logger.warning(f"O*NET taxonomy population skipped: {exc}")

    yield

    try:
        from services.redis_service import close as close_redis
        await close_redis()
        logger.info("Redis connection closed")
    except Exception:
        pass

    logger.info("Application shutdown complete")


app = FastAPI(
    title="AI-Adaptive Onboarding Engine",
    description=(
        "Dynamically generates personalized learning pathways by analyzing "
        "skill gaps between a candidate's resume and a target job description."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RequestIdMiddleware)
app.add_middleware(TimingMiddleware)
app.add_middleware(RateLimitMiddleware, max_requests=100, window_seconds=60)

app.include_router(health.router, prefix="/api/v1", tags=["Health"])
app.include_router(upload.router, prefix="/api/v1", tags=["Upload"])
app.include_router(analyze.router, prefix="/api/v1", tags=["Analyze"])
app.include_router(pathway.router, prefix="/api/v1", tags=["Pathway"])


@app.exception_handler(OnboardingBaseError)
async def onboarding_error_handler(request: Request, exc: OnboardingBaseError):
    """Global handler for all custom application exceptions."""
    status_map = {
        GroundingError: 422,
        SessionNotFoundError: 404,
        FileValidationError: 400,
    }
    status = status_map.get(type(exc), 500)
    return JSONResponse(
        status_code=status,
        content={
            "error": type(exc).__name__,
            "message": exc.message,
            "detail": exc.detail,
        },
    )


@app.get("/", tags=["Root"])
async def root():
    """Root endpoint with API information."""
    return {
        "name": "AI-Adaptive Onboarding Engine",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/v1/health",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
