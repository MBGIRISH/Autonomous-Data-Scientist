"""FastAPI application entry point."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import auth, chat, datasets, experiments, models, projects, reports
from app.core.config import settings
from app.core.logging import get_logger, setup_logging

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    # Ensure artifact directories exist
    for dir_path in [settings.UPLOAD_DIR, settings.ARTIFACTS_DIR, settings.MODELS_DIR,
                     settings.CHARTS_DIR, settings.REPORTS_DIR]:
        Path(dir_path).mkdir(parents=True, exist_ok=True)

    logger.info("startup_complete", env=settings.ENVIRONMENT)
    yield
    logger.info("shutdown")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Autonomous Data Scientist — AI-powered end-to-end ML pipeline",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[str(o) for o in settings.BACKEND_CORS_ORIGINS] or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)


# Catch-all error middleware — runs INSIDE the CORS middleware so errors keep CORS headers
@app.middleware("http")
async def global_exception_middleware(request: Request, call_next):
    try:
        return await call_next(request)
    except Exception as exc:
        logger.error("unhandled_exception", path=str(request.url), error=str(exc))
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "An internal server error occurred."},
        )


# Health check
@app.get("/health", tags=["health"])
async def health_check() -> dict:
    return {"status": "healthy", "version": settings.APP_VERSION, "env": settings.ENVIRONMENT}


# Register routers
api_prefix = "/api/v1"
app.include_router(auth.router, prefix=api_prefix)
app.include_router(projects.router, prefix=api_prefix)
app.include_router(datasets.router, prefix=api_prefix)
app.include_router(experiments.router, prefix=api_prefix)
app.include_router(models.router, prefix=api_prefix)
app.include_router(reports.router, prefix=api_prefix)
app.include_router(chat.router, prefix=api_prefix)
