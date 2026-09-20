"""Ticket schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import Field

from db.models.ticket import TicketPriority, TicketStatus
from schemas.base import BaseSchema, TimestampSchema


class TicketCreate(BaseSchema):
    """Create ticket."""

    subject: str = Field(..., min_length=3, max_length=255)
    description: str | None = None
    priority: TicketPriority = TicketPriority.MEDIUM
    category: str | None = None
    tags: list[str] = []
    conversation_id: UUID | None = None


class TicketUpdate(BaseSchema):
    """Update ticket."""

    subject: str | None = None
    description: str | None = None
    status: TicketStatus | None = None
    priority: TicketPriority | None = None
    assigned_to: UUID | None = None
    tags: list[str] | None = None


class TicketResponse(TimestampSchema):
    """Ticket response."""

    id: UUID
    subject: str
    description: str | None
    status: TicketStatus
    priority: TicketPriority
    assigned_to: UUID | None
    user_id: UUID | None
    session_id: UUID | None
    conversation_id: UUID | None
    agent_type: str | None
    category: str | None
    tags: list[str]
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None = None
