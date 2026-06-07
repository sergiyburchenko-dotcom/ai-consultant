"""Ticket schemas."""
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import Field

from db.models.ticket import TicketPriority, TicketStatus
from schemas.base import BaseSchema, TimestampSchema


class TicketCreate(BaseSchema):
    """Create ticket."""

    subject: str = Field(..., min_length=3, max_length=255)
    description: Optional[str] = None
    priority: TicketPriority = TicketPriority.MEDIUM
    category: Optional[str] = None
    tags: List[str] = []
    conversation_id: Optional[UUID] = None


class TicketUpdate(BaseSchema):
    """Update ticket."""

    subject: Optional[str] = None
    description: Optional[str] = None
    status: Optional[TicketStatus] = None
    priority: Optional[TicketPriority] = None
    assigned_to: Optional[UUID] = None
    tags: Optional[List[str]] = None


class TicketResponse(TimestampSchema):
    """Ticket response."""

    id: UUID
    subject: str
    description: Optional[str]
    status: TicketStatus
    priority: TicketPriority
    assigned_to: Optional[UUID]
    user_id: Optional[UUID]
    session_id: Optional[UUID]
    conversation_id: Optional[UUID]
    agent_type: Optional[str]
    category: Optional[str]
    tags: List[str]
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime] = None
