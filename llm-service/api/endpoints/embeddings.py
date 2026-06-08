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

    # Batch if needed
    if len(inputs) > settings.EMBEDDING_BATCH_SIZE:
        # Process in batches
        all_embeddings = []
        for i in range(0, len(inputs), settings.EMBEDDING_BATCH_SIZE):
            batch = inputs[i:i + settings.EMBEDDING_BATCH_SIZE]
            try:
                result = await ollama_client.embeddings(
                    model=request.model,
                    prompt=batch,
                    keep_alive=request.keep_alive,
                )
                all_embeddings.extend(result.get("embedding", []))
            except Exception as e:
                logger.error("embeddings_batch_failed", error=str(e))
                raise HTTPException(status_code=500, detail=str(e))
        embeddings = all_embeddings
    else:
        try:
            # Ollama /api/embeddings expects prompt as string
            prompt_text = inputs[0] if len(inputs) == 1 else "\n".join(inputs)
            result = await ollama_client.embeddings(
                model=request.model,
                prompt=prompt_text,
                keep_alive=request.keep_alive,
            )
            # Handle both single and batch response
            if isinstance(result.get("embedding"), list) and result["embedding"] and isinstance(result["embedding"][0], list):
                embeddings = result["embedding"]
            else:
                embeddings = [result.get("embedding", [])]
        except Exception as e:
            logger.error("embeddings_failed", error=str(e))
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
