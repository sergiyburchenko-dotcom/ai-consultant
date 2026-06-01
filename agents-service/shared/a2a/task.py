"""A2A task types."""
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import uuid4

from pydantic import BaseModel, Field

from shared.a2a.message import A2AMessage


class TaskState(str, Enum):
    """Task lifecycle states."""

    PENDING = "pending"  # accepted, not started
    QUEUED = "queued"  # waiting for resources
    WORKING = "working"  # actively processing
    INPUT_REQUIRED = "input-required"  # needs more user input
    AUTH_REQUIRED = "auth-required"  # needs auth
    COMPLETED = "completed"  # done successfully
    FAILED = "failed"  # error
    CANCELED = "canceled"  # user/system canceled
    REJECTED = "rejected"  # agent rejected
    UNKNOWN = "unknown"


TERMINAL_STATES = {
    TaskState.COMPLETED,
    TaskState.FAILED,
    TaskState.CANCELED,
    TaskState.REJECTED,
}


class TaskStatus(BaseModel):
    """Current status of a task."""

    state: TaskState
    message: Optional[A2AMessage] = None
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    progress: Optional[float] = None  # 0.0 - 1.0


class Artifact(BaseModel):
    """Task output artifact."""

    id: str = Field(default_factory=lambda: uuid4().hex)
    type: str = "text"  # text, file, data
    title: Optional[str] = None
    description: Optional[str] = None
    content: Any  # text str, dict (for data), or file info
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class Task(BaseModel):
    """A2A Task — unit of work."""

    id: str = Field(default_factory=lambda: uuid4().hex)
    session_id: Optional[str] = None
    status: TaskStatus = Field(
        default_factory=lambda: TaskStatus(state=TaskState.PENDING)
    )
    artifacts: List[Artifact] = Field(default_factory=list)
    history: List[A2AMessage] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())

    def is_terminal(self) -> bool:
        return self.status.state in TERMINAL_STATES

    def update_status(
        self,
        state: TaskState,
        message: Optional[A2AMessage] = None,
        progress: Optional[float] = None,
    ) -> None:
        self.status = TaskStatus(
            state=state,
            message=message,
            progress=progress,
        )
        self.updated_at = datetime.utcnow().isoformat()

    def add_artifact(self, artifact: Artifact) -> None:
        self.artifacts.append(artifact)
        self.updated_at = datetime.utcnow().isoformat()

    def add_message(self, message: A2AMessage) -> None:
        self.history.append(message)
        self.updated_at = datetime.utcnow().isoformat()
