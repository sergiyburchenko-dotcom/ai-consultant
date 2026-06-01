"""Chat completion endpoints (OpenAI-compatible)."""
import json
import time
import uuid
from typing import AsyncIterator, List

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from core.config import settings
from core.logging import get_logger
from models.schemas import (
    ChatCompletionChunk,
    ChatCompletionChunkChoice,
    ChatCompletionChoice,
    ChatCompletionRequest,
    ChatCompletionResponse,
    ChatMessage,
    DeltaContent,
    UsageInfo,
)
from services import ollama_client

router = APIRouter()
logger = get_logger(__name__)


def _build_options(request: ChatCompletionRequest) -> dict:
    """Build Ollama options from request."""
    options = {}

    if request.temperature is not None:
        options["temperature"] = request.temperature
    if request.top_p is not None:
        options["top_p"] = request.top_p
    if request.max_tokens is not None:
        options["num_predict"] = request.max_tokens
    if request.presence_penalty is not None:
        options["presence_penalty"] = request.presence_penalty
    if request.frequency_penalty is not None:
        options["frequency_penalty"] = request.frequency_penalty
    if request.stop is not None:
        options["stop"] = (
            request.stop if isinstance(request.stop, list) else [request.stop]
        )

    # Default num_ctx if not set
    options.setdefault("num_ctx", settings.LLM_CONTEXT_LENGTH)

    # Merge with custom options
    if request.options:
        options.update(request.options)

    return options


def _count_tokens_estimate(text: str) -> int:
    """Rough token estimation (4 chars per token)."""
    return max(1, len(text) // 4)


@router.post("/v1/chat/completions")
async def chat_completions(request: ChatCompletionRequest):
    """OpenAI-compatible chat completions."""
    # Validate messages
    if not request.messages:
        raise HTTPException(status_code=422, detail="messages is required")

    # Limit messages
    if len(request.messages) > settings.MAX_MESSAGES:
        request.messages = request.messages[-settings.MAX_MESSAGES:]

    # Convert messages to Ollama format
    messages = [
        {"role": m.role, "content": m.content}
        for m in request.messages
    ]

    options = _build_options(request)

    # ========== Streaming ==========
    if request.stream:
        return StreamingResponse(
            _stream_chat_completion(
                model=request.model,
                messages=messages,
                options=options,
                format=request.format,
                keep_alive=request.keep_alive,
            ),
            media_type="text/event-stream",
        )

    # ========== Non-streaming ==========
    try:
        result = await ollama_client.chat(
            model=request.model,
            messages=messages,
            options=options,
            format=request.format,
            keep_alive=request.keep_alive,
        )

        response_message = result.get("message", {})

        # Usage
        prompt_tokens = _count_tokens_estimate(
            " ".join(m["content"] for m in messages)
        )
        completion_tokens = result.get("eval_count", 0)
        total_tokens = prompt_tokens + completion_tokens

        return ChatCompletionResponse(
            id=f"chatcmpl-{uuid.uuid4().hex[:24]}",
            created=int(time.time()),
            model=request.model,
            choices=[
                ChatCompletionChoice(
                    index=0,
                    message=ChatMessage(
                        role=response_message.get("role", "assistant"),
                        content=response_message.get("content", ""),
                    ),
                    finish_reason=(
                        "stop" if result.get("done") else "length"
                    ),
                )
            ],
            usage=UsageInfo(
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
            ),
        )
    except Exception as e:
        logger.error("chat_completion_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


async def _stream_chat_completion(
    model: str,
    messages: List[dict],
    options: dict,
    format: str | None = None,
    keep_alive: str | None = None,
) -> AsyncIterator[str]:
    """Stream chat completion as SSE."""
    completion_id = f"chatcmpl-{uuid.uuid4().hex[:24]}"
    created = int(time.time())

    try:
        # First chunk with role
        first_chunk = ChatCompletionChunk(
            id=completion_id,
            created=created,
            model=model,
            choices=[
                ChatCompletionChunkChoice(
                    index=0,
                    delta=DeltaContent(role="assistant"),
                    finish_reason=None,
                )
            ],
        )
        yield f"data: {first_chunk.model_dump_json()}\n\n"

        # Stream content
        async for chunk in ollama_client.chat_stream(
            model=model,
            messages=messages,
            options=options,
            format=format,
            keep_alive=keep_alive,
        ):
            content = chunk.get("message", {}).get("content", "")
            done = chunk.get("done", False)

            if content:
                stream_chunk = ChatCompletionChunk(
                    id=completion_id,
                    created=created,
                    model=model,
                    choices=[
                        ChatCompletionChunkChoice(
                            index=0,
                            delta=DeltaContent(content=content),
                            finish_reason=None,
                        )
                    ],
                )
                yield f"data: {stream_chunk.model_dump_json()}\n\n"

            if done:
                # Final chunk with finish_reason
                final_chunk = ChatCompletionChunk(
                    id=completion_id,
                    created=created,
                    model=model,
                    choices=[
                        ChatCompletionChunkChoice(
                            index=0,
                            delta=DeltaContent(),
                            finish_reason="stop",
                        )
                    ],
                )
                yield f"data: {final_chunk.model_dump_json()}\n\n"
                break

        yield "data: [DONE]\n\n"

    except Exception as e:
        logger.error("stream_chat_failed", error=str(e))
        error_data = {"error": str(e)}
        yield f"data: {json.dumps(error_data)}\n\n"
        yield "data: [DONE]\n\n"
