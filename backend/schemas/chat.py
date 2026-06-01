"""Chat & Message schemas."""
from datetime import datetime
from typing import List, Literal, Optional
from uuid import UUID

from pydantic import Field

from schemas.base import BaseSchema, TimestampSchema


# ===========================
# Session
# ===========================
class SessionCreate(BaseSchema):
    """Create new session."""

    user_agent: Optional[str] = None
    language: str = "uk"


class SessionResponse(BaseSchema):
    """Session response."""

    id: UUID
    session_token: str
    status: str
    started_at: datetime
    last_activity_at: datetime
    ended_at: Optional[datetime] = None
    total_messages: int
    total_duration_seconds: int
    user_id: Optional[UUID] = None


class SessionEnd(BaseSchema):
    """End session."""

    satisfaction_score: Optional[int] = Field(None, ge=1, le=5)


# ===========================
# Conversation
# ===========================
class ConversationCreate(BaseSchema):
    """Create conversation."""

    title: Optional[str] = None
    primary_agent: str = "general"


class ConversationResponse(BaseSchema):
    """Conversation response."""

    id: UUID
    session_id: UUID
    title: Optional[str]
    primary_agent: str
    agents_involved: List[str]
    is_active: bool
    started_at: datetime
    last_message_at: datetime
    ended_at: Optional[datetime] = None
    message_count: int


# ===========================
# Message
# ===========================
class MessageCreate(BaseSchema):
    """Create message (text)."""

    content: str = Field(..., min_length=1, max_length=10000)
    content_type: str = "text"
    attachments: List[dict] = []


class MessageResponse(BaseSchema):
    """Message response."""

    id: UUID
    conversation_id: UUID
    role: str
    agent_type: Optional[str] = None
    content: str
    content_type: str
    audio_url: Optional[str] = None
    video_url: Optional[str] = None
    sources: List[dict] = []
    tool_calls: List[dict] = []
    tokens_used: Optional[int] = None
    latency_ms: Optional[int] = None
    created_at: datetime


class ChatRequest(BaseSchema):
    """Chat request (single message + history)."""

    message: str = Field(..., min_length=1, max_length=10000)
    conversation_id: Optional[UUID] = None
    stream: bool = False
    language: str = "uk"
    context: Optional[dict] = None


class ChatResponse(BaseSchema):
    """Chat response (non-streaming)."""

    conversation_id: UUID
    message_id: UUID
    content: str
    audio_url: Optional[str] = None
    video_url: Optional[str] = None
    agent_type: str
    sources: List[dict] = []
    tokens_used: Optional[int] = None
    latency_ms: int


class StreamChunk(BaseSchema):
    """Streaming response chunk."""

    type: Literal["start", "content", "audio", "video", "sources", "end", "error"]
    content: Optional[str] = None
    audio_url: Optional[str] = None
    video_url: Optional[str] = None
    sources: Optional[List[dict]] = None
    agent_type: Optional[str] = None
    message_id: Optional[UUID] = None
    error: Optional[str] = None


# ===========================
# Voice chat
# ===========================
class VoiceChatResponse(BaseSchema):
    """Voice chat response (STT + LLM + TTS)."""

    user_text: str
    assistant_text: str
    audio_url: str
    video_url: Optional[str] = None
    sources: List[dict] = []
    duration_ms: int
