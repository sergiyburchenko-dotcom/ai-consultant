"""
LLM Service - FastAPI wrapper for Ollama
Provides OpenAI-compatible API for LLM inference
"""
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from fastapi.exceptions import HTTPException as FastAPIHTTPException

from api.endpoints import chat, completions, embeddings, models as models_endpoint
from core.config import settings
from core.exceptions import AppException
from core.logging import setup_logging, get_logger
from services import ModelManager, ollama_client

# Setup logging
setup_logging()
logger = get_logger(__name__)


# ===========================
# Lifespan
# ===========================
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Application lifespan: startup/shutdown."""
    # Startup
    logger.info("llm_service_starting", version=settings.VERSION, env=settings.ENVIRONMENT)

    # Connect to Ollama
    await ollama_client.connect()

    # Check Ollama availability
    ollama_ok = await ollama_client.health_check()
    if not ollama_ok:
        logger.error("ollama_unavailable", url=settings.OLLAMA_HOST)
    else:
        # Auto-setup models
        manager = ModelManager(ollama_client)

        if settings.AUTO_PULL_MODEL:
            try:
                # Ensure default model
                models = await ollama_client.list_models()
                model_names = [m["name"] for m in models]

                # Check base model
                if not any(settings.DEFAULT_MODEL in n for n in model_names):
                    logger.info("pulling_default_model", model=settings.DEFAULT_MODEL)
                    async for progress in ollama_client.pull_model(settings.DEFAULT_MODEL):
                        if progress.get("status") in ["success", "complete"]:
                            logger.info("default_model_pulled", model=settings.DEFAULT_MODEL)
                            break

                # Create custom model if not exists
                if not any(settings.CUSTOM_MODEL_NAME in n for n in model_names):
                    if settings.AUTO_CREATE_CUSTOM:
                        from services.model_manager import CONSULTANT_MODELFILE
                        logger.info("creating_custom_model", model=settings.CUSTOM_MODEL_NAME)
                        async for progress in ollama_client.create_model(
                            settings.CUSTOM_MODEL_NAME,
                            CONSULTANT_MODELFILE,
                        ):
                            if progress.get("status") in ["success", "complete"]:
                                logger.info("custom_model_created", model=settings.CUSTOM_MODEL_NAME)
                                break

                # Preload
                if settings.PRELOAD_MODEL:
                    await ollama_client.preload_model(settings.CUSTOM_MODEL_NAME)

            except Exception as e:
                logger.error("auto_setup_failed", error=str(e))

    logger.info("llm_service_started")

    yield

    # Shutdown
    logger.info("llm_service_stopping")
    await ollama_client.close()
    logger.info("llm_service_stopped")


# ===========================
# App
# ===========================
app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="OpenAI-compatible LLM API powered by Ollama",
    docs_url="/docs" if settings.ENVIRONMENT != "production" else None,
    redoc_url="/redoc" if settings.ENVIRONMENT != "production" else None,
    openapi_url="/openapi.json" if settings.ENVIRONMENT != "production" else None,
    lifespan=lifespan,
)


# ===========================
# Middleware
# ===========================
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(GZipMiddleware, minimum_size=1000)


# ===========================
# Exception handlers
# ===========================
@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    """Handle application exceptions."""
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
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error_code": "http_error",
            "message": str(exc.detail),
            "details": {},
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Handle validation errors."""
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
    """Handle unhandled exceptions."""
    logger.exception("unhandled_exception", error=str(exc), path=request.url.path)
    return JSONResponse(
        status_code=500,
        content={
            "error_code": "internal_error",
            "message": "Internal server error",
            "details": {},
        },
    )


# ===========================
# Routers
# ===========================
app.include_router(models_endpoint.router, tags=["models"])
app.include_router(chat.router, tags=["chat"])
app.include_router(completions.router, tags=["completions"])
app.include_router(embeddings.router, tags=["embeddings"])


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
        "ollama": settings.OLLAMA_HOST,
        "default_model": settings.CUSTOM_MODEL_NAME,
        "endpoints": {
            "openai_chat": "/v1/chat/completions",
            "openai_completions": "/v1/completions",
            "openai_embeddings": "/v1/embeddings",
            "models": "/v1/models",
            "health": "/health",
            "docs": "/docs" if settings.ENVIRONMENT != "production" else None,
        },
    }


@app.get("/health")
async def health() -> dict:
    """Simple health check."""
    return {"status": "healthy", "version": settings.VERSION}


@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint."""
    lines = [
        "# HELP llm_up Whether the LLM service is up.",
        "# TYPE llm_up gauge",
        "llm_up 1",
        "# HELP llm_version_info LLM service version.",
        "# TYPE llm_version_info gauge",
        f'llm_version_info{{version="{settings.VERSION}"}} 1',
    ]
    return PlainTextResponse("\n".join(lines) + "\n")
