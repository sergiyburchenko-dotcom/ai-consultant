"""
TTS Service - Text-to-Speech using Silero
"""
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from fastapi.exceptions import HTTPException as FastAPIHTTPException

from api.endpoints import synthesize
from core.config import settings
from core.exceptions import AppException
from core.logging import setup_logging, get_logger
from services import tts_engine

# Setup
setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Startup/shutdown."""
    logger.info("tts_service_starting", version=settings.VERSION, env=settings.ENVIRONMENT)

    try:
        await tts_engine.load()
    except Exception as e:
        logger.error("model_preload_failed", error=str(e))

    logger.info("tts_service_started")

    yield

    logger.info("tts_service_stopping")
    await tts_engine.unload()
    logger.info("tts_service_stopped")


# App
app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Text-to-Speech service using Silero TTS",
    docs_url="/docs" if settings.ENVIRONMENT != "production" else None,
    redoc_url="/redoc" if settings.ENVIRONMENT != "production" else None,
    openapi_url="/openapi.json" if settings.ENVIRONMENT != "production" else None,
    lifespan=lifespan,
)

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(GZipMiddleware, minimum_size=1000)


# Exception handlers
@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"error_code": exc.error_code, "message": exc.message, "details": exc.details},
    )


@app.exception_handler(FastAPIHTTPException)
async def http_exception_handler(request: Request, exc: FastAPIHTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"error_code": "http_error", "message": str(exc.detail), "details": {}},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError,
) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={
            "error_code": "validation_error",
            "message": "Invalid request data",
            "details": {"errors": exc.errors()},
        },
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("unhandled_exception", error=str(exc), path=request.url.path)
    return JSONResponse(
        status_code=500,
        content={"error_code": "internal_error", "message": "Internal server error", "details": {}},
    )


# Routers
app.include_router(synthesize.router, tags=["synthesis"])


# Root
@app.get("/")
async def root():
    return {
        "name": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "status": "running",
        "model": settings.TTS_MODEL_VERSION,
        "default_speaker": settings.DEFAULT_SPEAKER,
        "endpoints": {
            "synthesize_json": "POST /v1/tts",
            "synthesize_binary": "POST /v1/tts/binary",
            "synthesize_stream": "POST /v1/tts/stream",
            "speakers": "GET /v1/speakers",
            "health": "GET /health",
            "docs": "/docs" if settings.ENVIRONMENT != "production" else None,
        },
    }


@app.get("/health")
async def health():
    from services.piper_tts import piper_tts
    piper_ok = piper_tts.is_available()
    return {
        "status": "healthy" if tts_engine.is_loaded() else "degraded",
        "version": settings.VERSION,
        "silero_loaded": tts_engine.is_loaded(),
        "piper_available": piper_ok,
    }


@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint."""
    loaded = tts_engine.is_loaded()
    lines = [
        "# HELP tts_up Whether the TTS service is up.",
        "# TYPE tts_up gauge",
        f"tts_up {1 if loaded else 0}",
        "# HELP tts_model_loaded Whether the Silero model is loaded.",
        "# TYPE tts_model_loaded gauge",
        f"tts_model_loaded {1 if loaded else 0}",
        "# HELP tts_version_info TTS service version.",
        "# TYPE tts_version_info gauge",
        f'tts_version_info{{version="{settings.VERSION}"}} 1',
    ]
    return PlainTextResponse("\n".join(lines) + "\n")
