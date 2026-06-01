"""Text completion endpoint (OpenAI-compatible legacy)."""
import json
import time
import uuid
from typing import AsyncIterator

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from core.config import settings
from core.logging import get_logger
from models.schemas import (
    CompletionChoice,
    CompletionRequest,
    CompletionResponse,
    UsageInfo,
)
from services import ollama_client

router = APIRouter()
logger = get_logger(__name__)


def _build_options(request: CompletionRequest) -> dict:
    """Build Ollama options."""
    options = {}
    if request.temperature is not None:
        options["temperature"] = request.temperature
    if request.top_p is not None:
        options["top_p"] = request.top_p
    if request.max_tokens is not None:
        options["num_predict"] = request.max_tokens
    if request.stop is not None:
        options["stop"] = (
            request.stop if isinstance(request.stop, list) else [request.stop]
        )
    options.setdefault("num_ctx", settings.LLM_CONTEXT_LENGTH)
    if request.options:
        options.update(request.options)
    return options


@router.post("/v1/completions")
async def create_completion(request: CompletionRequest):
    """OpenAI-compatible text completion."""
    if isinstance(request.prompt, list) and len(request.prompt) > 1:
        raise HTTPException(
            status_code=400,
            detail="Multiple prompts not supported, use n=1",
        )

    prompt = (
        request.prompt[0] if isinstance(request.prompt, list) else request.prompt
    )

    if len(prompt) > settings.MAX_PROMPT_LENGTH:
        raise HTTPException(
            status_code=400,
            detail=f"Prompt too long (max {settings.MAX_PROMPT_LENGTH} chars)",
        )

    options = _build_options(request)

    # Streaming
    if request.stream:
        return StreamingResponse(
            _stream_completion(
                model=request.model,
                prompt=prompt,
                system=request.system,
                context=request.context,
                options=options,
                format=request.format,
                keep_alive=request.keep_alive,
            ),
            media_type="text/event-stream",
        )

    # Non-streaming
    try:
        result = await ollama_client.generate(
            model=request.model,
            prompt=prompt,
            system=request.system,
            context=request.context,
            options=options,
            format=request.format,
            keep_alive=request.keep_alive,
        )

        prompt_tokens = max(1, len(prompt) // 4)
        completion_tokens = result.get("eval_count", 0)
        total_tokens = prompt_tokens + completion_tokens

        return CompletionResponse(
            id=f"cmpl-{uuid.uuid4().hex[:24]}",
            created=int(time.time()),
            model=request.model,
            choices=[
                CompletionChoice(
                    text=result.get("response", ""),
                    index=0,
                    finish_reason="stop" if result.get("done") else "length",
                )
            ],
            usage=UsageInfo(
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
            ),
        )
    except Exception as e:
        logger.error("completion_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


async def _stream_completion(
    model: str,
    prompt: str,
    system: str | None,
    context: list[int] | None,
    options: dict,
    format: str | None,
    keep_alive: str | None,
) -> AsyncIterator[str]:
    """Stream text completion."""
    completion_id = f"cmpl-{uuid.uuid4().hex[:24]}"
    created = int(time.time())

    try:
        async for chunk in ollama_client.generate_stream(
            model=model,
            prompt=prompt,
            system=system,
            context=context,
            options=options,
            format=format,
            keep_alive=keep_alive,
        ):
            text = chunk.get("response", "")
            done = chunk.get("done", False)

            chunk_data = {
                "id": completion_id,
                "object": "text_completion",
                "created": created,
                "model": model,
                "choices": [
                    {
                        "text": text,
                        "index": 0,
                        "finish_reason": "stop" if done else None,
                    }
                ],
            }

            if text:
                yield f"data: {json.dumps(chunk_data)}\n\n"

            if done:
                break

        yield "data: [DONE]\n\n"
    except Exception as e:
        logger.error("stream_completion_failed", error=str(e))
        yield f"data: {json.dumps({'error': str(e)})}\n\n"
        yield "data: [DONE]\n\n"


# Custom generate endpoint
@router.post("/v1/generate")
async def generate(request: dict):
    """Custom generate endpoint (internal use)."""
    model = request.get("model", settings.CUSTOM_MODEL_NAME)
    prompt = request.get("prompt", "")
    system = request.get("system")
    context = request.get("context")
    temperature = request.get("temperature")
    max_tokens = request.get("max_tokens")
    stop = request.get("stop")
    stream = request.get("stream", False)
    format = request.get("format")
    keep_alive = request.get("keep_alive")

    if not prompt:
        raise HTTPException(status_code=422, detail="prompt is required")

    options = {
        "num_ctx": settings.LLM_CONTEXT_LENGTH,
    }
    if temperature is not None:
        options["temperature"] = temperature
    if max_tokens is not None:
        options["num_predict"] = max_tokens
    if stop is not None:
        options["stop"] = stop if isinstance(stop, list) else [stop]

    if stream:
        return StreamingResponse(
            ollama_client.generate_stream(
                model=model,
                prompt=prompt,
                system=system,
                context=context,
                options=options,
                format=format,
                keep_alive=keep_alive,
            ),
            media_type="application/x-ndjson",
        )

    try:
        result = await ollama_client.generate(
            model=model,
            prompt=prompt,
            system=system,
            context=context,
            options=options,
            format=format,
            keep_alive=keep_alive,
        )
        return result
    except Exception as e:
        logger.error("generate_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))
