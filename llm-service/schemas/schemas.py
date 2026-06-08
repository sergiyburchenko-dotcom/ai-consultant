"""Pydantic schemas for llm-service API."""
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class BaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class HealthResponse(BaseSchema):
    status: str
    version: str
    ollama_running: bool
    models: List[str] = Field(default_factory=list)
    gpu_available: bool = False
    gpu_memory_used_mb: Optional[float] = None
    gpu_memory_total_mb: Optional[float] = None


class ModelInfo(BaseSchema):
    id: str
    object: str = "model"
    created: int
    owned_by: str = "ollama"
    size: Optional[int] = None
    family: Optional[str] = None
    parameter_size: Optional[str] = None
    quantization_level: Optional[str] = None


class ModelList(BaseSchema):
    object: str = "list"
    data: List[ModelInfo] = Field(default_factory=list)


class ChatMessage(BaseSchema):
    role: str
    content: str
    name: Optional[str] = None


class ChatRequest(BaseSchema):
    model: str
    messages: List[ChatMessage]
    temperature: Optional[float] = 0.7
    top_p: Optional[float] = 0.9
    top_k: Optional[int] = 40
    max_tokens: Optional[int] = 2048
    stream: bool = False
    stop: Optional[List[str]] = None
    system: Optional[str] = None
    presence_penalty: Optional[float] = None
    frequency_penalty: Optional[float] = None
    options: Optional[Dict[str, Any]] = None
    format: Optional[str] = None
    keep_alive: Optional[str] = None
    seed: Optional[int] = None
    num_predict: Optional[int] = None
    raw: Optional[bool] = None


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
    choices: List[ChatChoice]
    usage: ChatUsage


class CompletionRequest(BaseSchema):
    model: str
    prompt: str
    temperature: Optional[float] = 0.7
    top_p: Optional[float] = 0.9
    top_k: Optional[int] = 40
    max_tokens: Optional[int] = 2048
    stream: bool = False
    stop: Optional[List[str]] = None
    system: Optional[str] = None
    context: Optional[int] = None
    format: Optional[str] = None
    keep_alive: Optional[str] = None
    options: Optional[Dict[str, Any]] = None


class CompletionChoice(BaseSchema):
    index: int = 0
    text: str
    finish_reason: str = "stop"


class CompletionResponse(BaseSchema):
    id: str
    object: str = "text_completion"
    created: int
    model: str
    choices: List[CompletionChoice]
    usage: ChatUsage


class EmbeddingRequest(BaseSchema):
    model: str
    input: Any  # str or List[str]
    encoding_format: Optional[str] = "float"
    keep_alive: Optional[str] = None


class EmbeddingData(BaseSchema):
    index: int
    object: str = "embedding"
    embedding: List[float]


class EmbeddingUsage(BaseSchema):
    prompt_tokens: int = 0
    total_tokens: int = 0


class EmbeddingResponse(BaseSchema):
    object: str = "list"
    data: List[EmbeddingData]
    model: str
    usage: EmbeddingUsage


class ChatCompletionChunkDelta(BaseSchema):
    role: Optional[str] = None
    content: Optional[str] = None


class ChatCompletionChunkChoice(BaseSchema):
    index: int = 0
    delta: ChatCompletionChunkDelta
    finish_reason: Optional[str] = None


class ChatCompletionChunk(BaseSchema):
    id: str
    object: str = "chat.completion.chunk"
    created: int
    model: str
    choices: List[ChatCompletionChunkChoice]


class DeltaContent(BaseSchema):
    role: Optional[str] = None
    content: Optional[str] = None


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
    choices: List[ChatCompletionChoice]
    usage: Optional["UsageInfo"] = None


class UsageInfo(BaseSchema):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
