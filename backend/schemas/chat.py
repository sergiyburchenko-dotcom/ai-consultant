"""Chat & Message schemas."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import Field

from schemas.base import BaseSchema


# ===========================
# Session
# ===========================
class SessionCreate(BaseSchema):
    """Create new session."""

    user_agent: str | None = None
    language: str = "uk"


class SessionResponse(BaseSchema):
    """Session response."""

    id: UUID
    session_token: str
    status: str
    started_at: datetime
    last_activity_at: datetime
    ended_at: datetime | None = None
    total_messages: int
    total_duration_seconds: int
    user_id: UUID | None = None


class SessionEnd(BaseSchema):
    """End session."""

    satisfaction_score: int | None = Field(None, ge=1, le=5)


# ===========================
# Conversation
# ===========================
class ConversationCreate(BaseSchema):
    """Create conversation."""

    title: str | None = None
    primary_agent: str = "general"


class ConversationResponse(BaseSchema):
    """Conversation response."""

    id: UUID
    session_id: UUID
    title: str | None
    primary_agent: str
    agents_involved: list[str]
    is_active: bool
    started_at: datetime
    last_message_at: datetime
    ended_at: datetime | None = None
    message_count: int


# ===========================
# Message
# ===========================
class MessageCreate(BaseSchema):
    """Create message (text)."""

    content: str = Field(..., min_length=1, max_length=10000)
    content_type: str = "text"
    attachments: list[dict] = []


class MessageResponse(BaseSchema):
    """Message response."""

    id: UUID
    conversation_id: UUID
    role: str
    agent_type: str | None = None
    content: str
    content_type: str
    audio_url: str | None = None
    video_url: str | None = None
    sources: list[dict] = []
    tool_calls: list[dict] = []
    tokens_used: int | None = None
    latency_ms: int | None = None
    created_at: datetime


class ChatRequest(BaseSchema):
    """Chat request (single message + history)."""

    message: str = Field(..., min_length=1, max_length=10000)
    conversation_id: UUID | None = None
    stream: bool = False
    language: str = "uk"
    context: dict | None = None


class ChatResponse(BaseSchema):
    """Chat response (non-streaming)."""

    conversation_id: UUID
    message_id: UUID
    content: str
    audio_url: str | None = None
    video_url: str | None = None
    agent_type: str
    sources: list[dict] = []
    tokens_used: int | None = None
    latency_ms: int


class StreamChunk(BaseSchema):
    """Streaming response chunk."""

    type: Literal["start", "content", "audio", "video", "sources", "end", "error"]
    content: str | None = None
    audio_url: str | None = None
    video_url: str | None = None
    sources: list[dict] | None = None
    agent_type: str | None = None
    message_id: UUID | None = None
    error: str | None = None


# ===========================
# Voice chat
# ===========================
class VoiceChatResponse(BaseSchema):
    """Voice chat response (STT + LLM + TTS)."""

    user_text: str
    assistant_text: str
    audio_url: str
    video_url: str | None = None
    sources: list[dict] = []
    duration_ms: int
