"""
AI Avatar Consultant - Backend API
FastAPI application entry point
"""
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from fastapi.exceptions import HTTPException as FastAPIHTTPException

from api.v1 import api_router
from core.config import settings
from core.exceptions import AppException
from core.logging import setup_logging, get_logger
from db.database import close_db, init_db
from db.redis import close_redis, init_redis
from middleware import RequestLoggingMiddleware
from services import (
    avatar_client,
    llm_client,
    orchestrator_client,
    stt_client,
    tts_client,
)

# Setup logging first
setup_logging()
logger = get_logger(__name__)


# ===========================
# Lifespan
# ===========================
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Application lifespan: startup and shutdown."""
    # Startup
    logger.info("application_starting", version=settings.VERSION, env=settings.ENVIRONMENT)

    # Init database
    try:
        await init_db()
    except Exception as e:
        logger.error("database_init_failed", error=str(e))

    # Init Redis
    try:
        await init_redis()
    except Exception as e:
        logger.error("redis_init_failed", error=str(e))

    # Connect service clients
    for client in [llm_client, stt_client, tts_client, avatar_client, orchestrator_client]:
        try:
            await client.connect()
        except Exception as e:
            logger.warning("service_client_connect_failed", client=client.__class__.__name__, error=str(e))

    logger.info("application_started")

    yield

    # Shutdown
    logger.info("application_stopping")

    # Close service clients
    for client in [llm_client, stt_client, tts_client, avatar_client, orchestrator_client]:
        try:
            await client.close()
        except Exception as e:
            logger.warning("service_client_close_failed", error=str(e))

    # Close DB & Redis
    try:
        await close_db()
    except Exception:
        pass
    try:
        await close_redis()
    except Exception:
        pass

    logger.info("application_stopped")


# ===========================
# App
# ===========================
app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="AI Avatar Consultant backend API for university applicants",
    docs_url="/docs" if settings.ENVIRONMENT != "production" else None,
    redoc_url="/redoc" if settings.ENVIRONMENT != "production" else None,
    openapi_url="/openapi.json" if settings.ENVIRONMENT != "production" else None,
    lifespan=lifespan,
)


# ===========================
# Middleware
# ===========================
# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID"],
)

# GZip — skip WebSocket (GZipMiddleware breaks WS protocol)
class SafeGZipMiddleware(GZipMiddleware):
    async def __call__(self, scope, receive, send):
        if scope["type"] == "websocket":
            return await self.app(scope, receive, send)
        return await super().__call__(scope, receive, send)

app.add_middleware(SafeGZipMiddleware, minimum_size=1000)

# Trusted host — disabled; nginx handles host validation
# if settings.ENVIRONMENT == "production":
#     app.add_middleware(
#         TrustedHostMiddleware,
#         allowed_hosts=settings.ALLOWED_HOSTS,
#     )

# Custom request logging
app.add_middleware(RequestLoggingMiddleware)


# ===========================
# Exception handlers
# ===========================
@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    """Handle application exceptions."""
    if request.scope.get("type") == "websocket":
        raise exc
    logger.warning(
        "app_exception",
        error_code=exc.error_code,
        message=exc.message,
        path=request.url.path,
    )
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error_code": exc.error_code,
            "message": exc.message,
            "details": exc.details,
        },
    )


@app.exception_handler(FastAPIHTTPException)
async def http_exception_handler(request: Request, exc: FastAPIHTTPException) -> JSONResponse:
    """Handle HTTP exceptions."""
    if request.scope.get("type") == "websocket":
        raise exc
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error_code": "http_error",
            "message": exc.detail,
            "details": {},
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Handle validation errors."""
    if request.scope.get("type") == "websocket":
        raise exc
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error_code": "validation_error",
            "message": "Invalid request data",
            "details": {"errors": exc.errors()},
        },
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle unhandled exceptions (HTTP only)."""
    # Don't intercept WebSocket exceptions — let FastAPI handle them natively
    if request.scope.get("type") == "websocket":
        raise exc
    logger.exception("unhandled_exception", error=str(exc), path=request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error_code": "internal_error",
            "message": "Internal server error",
            "details": {},
        },
    )


# ===========================
# Routers
# ===========================
app.include_router(api_router, prefix=settings.API_V1_PREFIX)


# ===========================
# Root
# ===========================
@app.get("/")
async def root() -> dict:
    """Root endpoint."""
    return {
        "name": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "status": "running",
        "environment": settings.ENVIRONMENT,
        "docs": "/docs" if settings.ENVIRONMENT != "production" else None,
    }


@app.get("/health")
async def root_health() -> dict:
    """Root health check (simple)."""
    return {"status": "healthy", "version": settings.VERSION}


@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint."""
    lines = [
        "# HELP backend_up Whether the backend is up.",
        "# TYPE backend_up gauge",
        "backend_up 1",
        "# HELP backend_version_info Backend version.",
        "# TYPE backend_version_info gauge",
        f'backend_version_info{{version="{settings.VERSION}"}} 1',
    ]
    return PlainTextResponse("\n".join(lines) + "\n")
