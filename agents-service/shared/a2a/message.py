"""A2A message types."""
from enum import Enum
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field


class Role(str, Enum):
    USER = "user"
    AGENT = "agent"
    SYSTEM = "system"


class TextPart(BaseModel):
    type: str = "text"
    text: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


class DataPart(BaseModel):
    type: str = "data"
    data: Dict[str, Any]
    metadata: Dict[str, Any] = Field(default_factory=dict)


class FilePart(BaseModel):
    type: str = "file"
    file: Dict[str, Any]  # {name, mimeType, bytes (base64) or uri}
    metadata: Dict[str, Any] = Field(default_factory=dict)


MessagePart = Union[TextPart, DataPart, FilePart]


class A2AMessage(BaseModel):
    """A2A message in conversation."""

    role: Role
    parts: List[MessagePart]
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def user_text(cls, text: str, metadata: Optional[dict] = None) -> "A2AMessage":
        return cls(
            role=Role.USER,
            parts=[TextPart(text=text)],
            metadata=metadata or {},
        )

    @classmethod
    def agent_text(cls, text: str, metadata: Optional[dict] = None) -> "A2AMessage":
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
