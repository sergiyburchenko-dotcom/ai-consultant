"""Agent task model (A2A tasks)."""
from datetime import datetime
from typing import TYPE_CHECKING, Optional
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from db.database import Base
from db.models.base import UUIDMixin

if TYPE_CHECKING:
    from db.models.conversation import Conversation
    from db.models.session import Session


class AgentTask(Base, UUIDMixin):
    """A2A task executed by an agent."""

    __tablename__ = "agent_tasks"

    a2a_task_id: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False, index=True
    )
    conversation_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    session_id: Mapped[Optional[UUID]] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("sessions.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    from_agent: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    to_agent: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(50), default="submitted", index=True)
    input_data: Mapped[dict] = mapped_column(JSONB, default=dict)
    output_data: Mapped[dict] = mapped_column(JSONB, default=dict)
    artifacts: Mapped[list] = mapped_column(JSONB, default=list)
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    duration_ms: Mapped[Optional[int]] = mapped_column(Integer)

    # Relationships
    conversation: Mapped[Optional["Conversation"]] = relationship("Conversation")
    session: Mapped[Optional["Session"]] = relationship("Session")
