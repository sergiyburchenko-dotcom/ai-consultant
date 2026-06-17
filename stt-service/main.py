"""
STT Service - Speech-to-Text using Faster-Whisper
"""
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from fastapi.exceptions import HTTPException as FastAPIHTTPException

from api.endpoints import transcribe
from core.config import settings
from core.exceptions import AppException
from core.logging import setup_logging, get_logger
from services import transcriber

# Setup logging
setup_logging()
logger = get_logger(__name__)


# ===========================
# Lifespan
# ===========================
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Startup/shutdown."""
    logger.info("stt_service_starting", version=settings.VERSION, env=settings.ENVIRONMENT)

    # Pre-load model
    if settings.AUTO_DOWNLOAD_MODEL:
        try:
            await transcriber.load()
        except Exception as e:
            logger.error("model_preload_failed", error=str(e))

    logger.info("stt_service_started")

    yield

    logger.info("stt_service_stopping")
    await transcriber.unload()
    logger.info("stt_service_stopped")


# ===========================
# App
# ===========================
app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Speech-to-Text service using Faster-Whisper",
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
app.include_router(transcribe.router, tags=["transcription"])


# Root
@app.get("/")
async def root():
    return {
        "name": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "status": "running",
        "model": settings.WHISPER_MODEL,
        "device": settings.WHISPER_DEVICE,
        "endpoints": {
            "transcribe_file": "POST /v1/transcribe",
            "transcribe_url": "POST /v1/transcribe_url",
            "websocket": "WS /v1/ws",
            "health": "GET /health",
            "docs": "/docs" if settings.ENVIRONMENT != "production" else None,
        },
    }


@app.get("/health")
async def health():
    return {"status": "healthy" if transcriber.is_loaded() else "degraded", "version": settings.VERSION}


@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint."""
    loaded = transcriber.is_loaded()
    lines = [
        "# HELP stt_up Whether the STT service is up.",
        "# TYPE stt_up gauge",
        f"stt_up {1 if loaded else 0}",
        "# HELP stt_model_loaded Whether the whisper model is loaded.",
        "# TYPE stt_model_loaded gauge",
        f"stt_model_loaded {1 if loaded else 0}",
        "# HELP stt_version_info STT service version.",
        "# TYPE stt_version_info gauge",
        f'stt_version_info{{version="{settings.VERSION}"}} 1',
    ]
    return PlainTextResponse("\n".join(lines) + "\n")
