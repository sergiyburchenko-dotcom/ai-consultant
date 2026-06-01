"""Health and model management endpoints."""
import time
from typing import List

from fastapi import APIRouter, HTTPException

from core.config import settings
from core.logging import get_logger
from models.schemas import HealthResponse, ModelInfo, ModelList
from services import ollama_client

router = APIRouter()
logger = get_logger(__name__)


@router.get("/health", response_model=HealthResponse)
async def health():
    """Detailed health check."""
    ollama_ok = await ollama_client.health_check()

    models = []
    default_model = settings.CUSTOM_MODEL_NAME

    if ollama_ok:
        try:
            models_data = await ollama_client.list_models()
            models = [m["name"] for m in models_data]
        except Exception as e:
            logger.warning("list_models_failed", error=str(e))

    return HealthResponse(
        status="healthy" if ollama_ok else "degraded",
        version=settings.VERSION,
        ollama={
            "url": settings.OLLAMA_HOST,
            "available": ollama_ok,
        },
        models=models,
        default_model=default_model,
        environment=settings.ENVIRONMENT,
    )


@router.get("/v1/models", response_model=ModelList)
async def list_models():
    """List all available models (OpenAI-compatible)."""
    try:
        models_data = await ollama_client.list_models()
        models = []

        for m in models_data:
            models.append(
                ModelInfo(
                    id=m["name"],
                    created=int(
                        m.get("modified_at", time.time())
                    ) if m.get("modified_at") else int(time.time()),
                    size=m.get("size"),
                    digest=m.get("digest"),
                    details={
                        "format": m.get("details", {}).get("format"),
                        "family": m.get("details", {}).get("family"),
                        "parameter_size": m.get("details", {}).get("parameter_size"),
                        "quantization_level": m.get("details", {}).get("quantization_level"),
                    },
                )
            )

        return ModelList(data=models)
    except Exception as e:
        logger.error("list_models_failed", error=str(e))
        raise HTTPException(status_code=503, detail=str(e))


@router.get("/v1/models/{model_id}", response_model=ModelInfo)
async def get_model(model_id: str):
    """Get model info (OpenAI-compatible)."""
    try:
        info = await ollama_client.show_model(model_id)
        return ModelInfo(
            id=model_id,
            created=int(time.time()),
            details=info,
        )
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Model {model_id} not found")


@router.delete("/v1/models/{model_id}")
async def delete_model(model_id: str):
    """Delete a model."""
    success = await ollama_client.delete_model(model_id)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to delete model")
    return {"status": "deleted", "model": model_id}


@router.post("/v1/models/{model_id}/pull")
async def pull_model(model_id: str):
    """Pull a model from Ollama registry."""
    from fastapi.responses import StreamingResponse
    import json

    async def event_stream():
        try:
            async for progress in ollama_client.pull_model(model_id):
                yield f"data: {json.dumps(progress)}\n\n"
            yield "data: {\"status\": \"success\"}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.post("/v1/models/{model_id}/copy")
async def copy_model(model_id: str, destination: str):
    """Copy a model."""
    success = await ollama_client.copy_model(model_id, destination)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to copy model")
    return {"status": "copied", "source": model_id, "destination": destination}


@router.post("/v1/models/{model_id}/preload")
async def preload_model(model_id: str):
    """Preload model into GPU memory."""
    await ollama_client.preload_model(model_id)
    return {"status": "preloaded", "model": model_id}


@router.post("/v1/models/{model_id}/unload")
async def unload_model(model_id: str):
    """Unload model from memory."""
    await ollama_client.unload_model(model_id)
    return {"status": "unloaded", "model": model_id}
