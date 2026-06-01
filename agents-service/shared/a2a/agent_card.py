"""Agent Card (capability advertisement)."""
from typing import List, Optional

from pydantic import BaseModel, Field, HttpUrl


class AgentSkill(BaseModel):
    """Single skill/capability of an agent."""

    id: str
    name: str
    description: str
    input_modes: List[str] = Field(default_factory=lambda: ["text"])
    output_modes: List[str] = Field(default_factory=lambda: ["text"])
    examples: List[str] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)


class AgentCapabilities(BaseModel):
    """Agent capability flags."""

    streaming: bool = True
    push_notifications: bool = False
    state_transition_history: bool = True
    multi_turn: bool = True


class AgentProvider(BaseModel):
    """Agent provider info."""

    organization: str
    url: Optional[str] = None


class AgentAuthentication(BaseModel):
    """Auth schemes supported."""

    schemes: List[str] = Field(default_factory=lambda: ["bearer"])
    credentials: Optional[str] = None


class AgentCard(BaseModel):
    """A2A Agent Card — advertised at /.well-known/agent.json."""

    name: str
    description: str
    version: str = "1.0.0"
    url: str  # base URL of the agent
    provider: Optional[AgentProvider] = None
    documentation_url: Optional[str] = None
    capabilities: AgentCapabilities = Field(default_factory=AgentCapabilities)
    skills: List[AgentSkill] = Field(default_factory=list)
    default_input_modes: List[str] = Field(default_factory=lambda: ["text"])
    default_output_modes: List[str] = Field(default_factory=lambda: ["text"])
    authentication: Optional[AgentAuthentication] = None
    metadata: dict = Field(default_factory=dict)
