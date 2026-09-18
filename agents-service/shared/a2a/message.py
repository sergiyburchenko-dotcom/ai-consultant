"""A2A message types."""
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class Role(str, Enum):
    USER = "user"
    AGENT = "agent"
    SYSTEM = "system"


class TextPart(BaseModel):
    type: str = "text"
    text: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class DataPart(BaseModel):
    type: str = "data"
    data: dict[str, Any]
    metadata: dict[str, Any] = Field(default_factory=dict)


class FilePart(BaseModel):
    type: str = "file"
    file: dict[str, Any]  # {name, mimeType, bytes (base64) or uri}
    metadata: dict[str, Any] = Field(default_factory=dict)


MessagePart = TextPart | DataPart | FilePart


class A2AMessage(BaseModel):
    """A2A message in conversation."""

    role: Role
    parts: list[MessagePart]
    metadata: dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def user_text(cls, text: str, metadata: dict | None = None) -> "A2AMessage":
        return cls(
            role=Role.USER,
            parts=[TextPart(text=text)],
            metadata=metadata or {},
        )

    @classmethod
    def agent_text(cls, text: str, metadata: dict | None = None) -> "A2AMessage":
        return cls(
            role=Role.AGENT,
            parts=[TextPart(text=text)],
            metadata=metadata or {},
        )

    @classmethod
    def system_text(cls, text: str) -> "A2AMessage":
        return cls(role=Role.SYSTEM, parts=[TextPart(text=text)])

    def text_content(self) -> str:
        """Concatenate text from all text parts."""
        return "".join(
            p.text for p in self.parts if isinstance(p, TextPart)
        )
