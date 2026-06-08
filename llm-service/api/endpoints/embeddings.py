"""Embeddings endpoint."""
import time

from fastapi import APIRouter, HTTPException

from core.config import settings
from core.logging import get_logger
from schemas import (
    EmbeddingData,
    EmbeddingRequest,
    EmbeddingResponse,
    UsageInfo,
)
from services import ollama_client

router = APIRouter()
logger = get_logger(__name__)


@router.post("/v1/embeddings", response_model=EmbeddingResponse)
async def create_embeddings(request: EmbeddingRequest):
    """OpenAI-compatible embeddings."""
    # Normalize input
    inputs = [request.input] if isinstance(request.input, str) else request.input

    if not inputs:
        raise HTTPException(status_code=422, detail="input is required")

    # Build embeddings one at a time (Ollama doesn't support batch natively)
    embeddings = []
    for inp in inputs:
        try:
            result = await ollama_client.embeddings(
                model=request.model,
                prompt=inp,
                keep_alive=request.keep_alive,
            )
            emb = result.get("embedding", [])
            embeddings.append(emb)
        except Exception as e:
            logger.error("embeddings_single_failed", error=str(e))
            raise HTTPException(status_code=500, detail=str(e))

    # Build response
    data = [
        EmbeddingData(
            index=i,
            embedding=emb,
        )
        for i, emb in enumerate(embeddings)
    ]

    # Usage
    total_tokens = sum(max(1, len(inp) // 4) for inp in inputs)

    return EmbeddingResponse(
        data=data,
        model=request.model,
        usage=UsageInfo(
            prompt_tokens=total_tokens,
            completion_tokens=0,
            total_tokens=total_tokens,
        ),
    )
