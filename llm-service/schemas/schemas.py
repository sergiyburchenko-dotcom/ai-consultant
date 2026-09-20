"""Pydantic schemas for llm-service API."""

from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class BaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class HealthResponse(BaseSchema):
    status: str
    version: str
    ollama_running: bool
    models: list[str] = Field(default_factory=list)
    gpu_available: bool = False
    gpu_memory_used_mb: float | None = None
    gpu_memory_total_mb: float | None = None


class ModelInfo(BaseSchema):
    id: str
    object: str = "model"
    created: int
    owned_by: str = "ollama"
    size: int | None = None
    family: str | None = None
    parameter_size: str | None = None
    quantization_level: str | None = None


class ModelList(BaseSchema):
    object: str = "list"
    data: list[ModelInfo] = Field(default_factory=list)


class ChatMessage(BaseSchema):
    role: str
    content: str
    name: str | None = None


class ChatRequest(BaseSchema):
    model: str
    messages: list[ChatMessage]
    temperature: float | None = 0.7
    top_p: float | None = 0.9
    top_k: int | None = 40
    max_tokens: int | None = 2048
    stream: bool = False
    stop: list[str] | None = None
    system: str | None = None
    presence_penalty: float | None = None
    frequency_penalty: float | None = None
    options: dict[str, Any] | None = None
    format: str | None = None
    keep_alive: str | None = None
    seed: int | None = None
    num_predict: int | None = None
    raw: bool | None = None


class ChatChoice(BaseSchema):
    index: int = 0
    message: ChatMessage
    finish_reason: str = "stop"


class ChatUsage(BaseSchema):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class ChatResponse(BaseSchema):
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: list[ChatChoice]
    usage: ChatUsage


class CompletionRequest(BaseSchema):
    model: str
    prompt: str
    temperature: float | None = 0.7
    top_p: float | None = 0.9
    top_k: int | None = 40
    max_tokens: int | None = 2048
    stream: bool = False
    stop: list[str] | None = None
    system: str | None = None
    context: int | None = None
    format: str | None = None
    keep_alive: str | None = None
    options: dict[str, Any] | None = None


class CompletionChoice(BaseSchema):
    index: int = 0
    text: str
    finish_reason: str = "stop"


class CompletionResponse(BaseSchema):
    id: str
    object: str = "text_completion"
    created: int
    model: str
    choices: list[CompletionChoice]
    usage: ChatUsage


class EmbeddingRequest(BaseSchema):
    model: str
    input: Any  # str or List[str]
    encoding_format: str | None = "float"
    keep_alive: str | None = None


class EmbeddingData(BaseSchema):
    index: int
    object: str = "embedding"
    embedding: list[float]


class EmbeddingUsage(BaseSchema):
    prompt_tokens: int = 0
    total_tokens: int = 0


class EmbeddingResponse(BaseSchema):
    object: str = "list"
    data: list[EmbeddingData]
    model: str
    usage: EmbeddingUsage


class ChatCompletionChunkDelta(BaseSchema):
    role: str | None = None
    content: str | None = None


class ChatCompletionChunkChoice(BaseSchema):
    index: int = 0
    delta: ChatCompletionChunkDelta
    finish_reason: str | None = None


class ChatCompletionChunk(BaseSchema):
    id: str
    object: str = "chat.completion.chunk"
    created: int
    model: str
    choices: list[ChatCompletionChunkChoice]


class DeltaContent(BaseSchema):
    role: str | None = None
    content: str | None = None


class ChatCompletionRequest(ChatRequest):
    pass


class ChatCompletionChoice(BaseSchema):
    index: int = 0
    message: ChatMessage
    finish_reason: str = "stop"


class ChatCompletionResponse(BaseSchema):
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: list[ChatCompletionChoice]
    usage: Optional["UsageInfo"] = None


class UsageInfo(BaseSchema):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
