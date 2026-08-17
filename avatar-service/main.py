"""Avatar service: FastAPI app for audio-driven avatar animation."""
import asyncio
import sys
import time
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)

from api.v1 import api_router
try:
    from api.endpoints.mediasoup import router as mediasoup_router
    MEDIASOUP_AVAILABLE = True
except ImportError as e:
    MEDIASOUP_AVAILABLE = False
    mediasoup_router = None
    import logging as _logging
    _logging.warning(f"Mediasoup module unavailable: {e}")
from core.config import settings
from core.exceptions import (
    AnimationError,
    AvatarNotFoundError,
    AvatarServiceError,
    ModelLoadError,
    ValidationError,
)
from core.logging import setup_logging, get_logger
from services.audio2video_pipeline import audio2video_pipeline
from services.avatar_manager import avatar_manager
from services.webrtc_streamer import webrtc_streamer

# Configure logging
setup_logging(settings.LOG_LEVEL, settings.LOG_FORMAT)
logger = get_logger(__name__)

# ==================== PROMETHEUS METRICS ====================
ANIMATION_REQUESTS = Gauge(
    "avanim",
    "Total animation requests",
    ["avatar_id", "status"],
)
ANIMATION_DURATION = Histogram(
    "avdur",
    "Animation processing duration",
    buckets=[0.1, 0.5, 1, 2, 5, 10, 30, 60],
)
FRAMES_GENERATED = Gauge(
    "avframes",
    "Total frames generated",
    ["avatar_id"],
)
MODEL_LOADED = Gauge(
    "avatar_model_loaded",
    "1 if model loaded, 0 otherwise",
)
ACTIVE_WEBRTC_SESSIONS = Gauge(
    "avatar_active_webrtc_sessions",
    "Active WebRTC sessions",
)


# ==================== LIFESPAN ====================
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown."""
    logger.info(
        "avatar_service_starting",
        version=settings.SERVICE_VERSION,
        device=settings.DEVICE,
        log_level=settings.LOG_LEVEL,
    )

    # Ensure directories
    Path(settings.OUTPUT_DIR).mkdir(parents=True, exist_ok=True)
    Path(settings.TEMP_DIR).mkdir(parents=True, exist_ok=True)
    Path(settings.AVATAR_ASSETS_DIR).mkdir(parents=True, exist_ok=True)

    # Log avatar inventory
    avatars = avatar_manager.list_avatars()
    logger.info("avatars_loaded", count=len(avatars), avatars=[a["id"] for a in avatars])

    # Pre-load model in background (don't block startup)
    preload_task = None
    if settings.PRELOAD_MODEL:
        preload_task = asyncio.create_task(audio2video_pipeline.initialize())
        logger.info("model_preload_started")
    else:
        logger.info("model_preload_skipped", reason="PRELOAD_MODEL=false")

    # Initialize WebRTC
    await webrtc_streamer.initialize()

    MODEL_LOADED.set(0)
    ACTIVE_WEBRTC_SESSIONS.set(0)

    logger.info("avatar_service_ready", host="0.0.0.0", port=settings.SERVICE_PORT)

    yield

    # Shutdown
    logger.info("avatar_service_shutting_down")

    if preload_task and not preload_task.done():
        preload_task.cancel()
        try:
            await preload_task
        except asyncio.CancelledError:
            pass

    await webrtc_streamer.shutdown()
    await audio2video_pipeline.shutdown()

    from api.endpoints.mediasoup import disconnect_all
    await disconnect_all()

    logger.info("avatar_service_stopped")


# ==================== APP ====================
app = FastAPI(
    title="Avatar Service",
    description=(
        "Audio-driven avatar animation service using LivePortrait. "
        "Generates real-time lip-synced avatar video from audio input."
    ),
    version=settings.SERVICE_VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Processing-Time", "X-Request-ID"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)


# ==================== MIDDLEWARE ====================
@app.middleware("http")
async def request_logger(request: Request, call_next):
    start = time.time()
    response: Response = await call_next(request)
    duration = time.time() - start
    response.headers["X-Processing-Time"] = f"{duration:.4f}"
    logger.info(
        "request_completed",
        method=request.method,
        path=request.url.path,
        status_code=response.status_code,
        duration=round(duration, 4),
        client=request.client.host if request.client else None,
    )
    return response


# ==================== EXCEPTION HANDLERS ====================
@app.exception_handler(AvatarNotFoundError)
async def avatar_not_found_handler(request: Request, exc: AvatarNotFoundError):
    return JSONResponse(
        status_code=404,
        content={"error": "avatar_not_found", "message": str(exc), "detail": exc.details},
    )


@app.exception_handler(AnimationError)
async def animation_error_handler(request: Request, exc: AnimationError):
    return JSONResponse(
        status_code=500,
        content={"error": "animation_failed", "message": str(exc), "detail": exc.details},
    )


@app.exception_handler(ModelLoadError)
async def model_load_error_handler(request: Request, exc: ModelLoadError):
    return JSONResponse(
        status_code=503,
        content={"error": "model_unavailable", "message": str(exc)},
    )


@app.exception_handler(ValidationError)
async def validation_error_handler(request: Request, exc: ValidationError):
    return JSONResponse(
        status_code=400,
        content={"error": "validation_error", "message": str(exc)},
    )


@app.exception_handler(AvatarServiceError)
async def avatar_service_error_handler(request: Request, exc: AvatarServiceError):
    return JSONResponse(
        status_code=500,
        content={"error": "internal_error", "message": str(exc), "detail": exc.details},
    )


# ==================== ROUTES ====================
app.include_router(api_router, prefix="/api/v1")
if MEDIASOUP_AVAILABLE and mediasoup_router:
    app.include_router(mediasoup_router, prefix="/api/v1")

# Static files (avatar images)
if Path(settings.AVATAR_ASSETS_DIR).exists():
    app.mount(
        settings.STATIC_URL_PREFIX,
        StaticFiles(directory=settings.AVATAR_ASSETS_DIR),
        name="avatars",
    )


@app.get("/", tags=["root"])
async def root():
    """Service root."""
    return {
        "service": "avatar-service",
        "version": settings.SERVICE_VERSION,
        "status": "running",
        "docs": "/docs",
        "endpoints": {
            "health": "/api/v1/health/",
            "animate": "/api/v1/animate/from-audio",
            "stream": "/api/v1/animate/stream",
            "websocket": "/api/v1/animate/ws",
            "avatars": "/api/v1/avatars/",
            "webrtc": "/api/v1/webrtc/sessions",
        },
    }


@app.get("/health", tags=["root"])
async def health():
    """Health check (used by backend)."""
    return {"status": "ok", "service": "avatar-service", "version": settings.SERVICE_VERSION}


@app.get("/metrics", tags=["monitoring"])
async def prometheus_metrics():
    """Prometheus metrics endpoint."""
    # Update dynamic gauges
    ACTIVE_WEBRTC_SESSIONS.set(len(webrtc_streamer.peers))
    from services.liveportrait_wrapper import liveportrait

    MODEL_LOADED.set(1 if liveportrait.is_loaded() else 0)

    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


# ==================== MAIN ====================
if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=settings.SERVICE_PORT,
        workers=settings.UVICORN_WORKERS,
        log_level=settings.LOG_LEVEL.lower(),
        access_log=True,
        timeout_keep_alive=300,
    )
