"""Agent Card (capability advertisement)."""

from pydantic import BaseModel, Field


class AgentSkill(BaseModel):
    """Single skill/capability of an agent."""

    id: str
    name: str
    description: str
    input_modes: list[str] = Field(default_factory=lambda: ["text"])
    output_modes: list[str] = Field(default_factory=lambda: ["text"])
    examples: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)


class AgentCapabilities(BaseModel):
    """Agent capability flags."""

    streaming: bool = True
    push_notifications: bool = False
    state_transition_history: bool = True
    multi_turn: bool = True


class AgentProvider(BaseModel):
    """Agent provider info."""

    organization: str
    url: str | None = None


class AgentAuthentication(BaseModel):
    """Auth schemes supported."""

    schemes: list[str] = Field(default_factory=lambda: ["bearer"])
    credentials: str | None = None


class AgentCard(BaseModel):
    """A2A Agent Card — advertised at /.well-known/agent.json."""

    name: str
    description: str
    version: str = "1.0.0"
    url: str  # base URL of the agent
    provider: AgentProvider | None = None
    documentation_url: str | None = None
    capabilities: AgentCapabilities = Field(default_factory=AgentCapabilities)
    skills: list[AgentSkill] = Field(default_factory=list)
    default_input_modes: list[str] = Field(default_factory=lambda: ["text"])
    default_output_modes: list[str] = Field(default_factory=lambda: ["text"])
    authentication: AgentAuthentication | None = None
    metadata: dict = Field(default_factory=dict)
