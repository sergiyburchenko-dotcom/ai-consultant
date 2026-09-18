"""Analytics schemas (P8-S5)."""
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class AnalyticsEventIn(BaseModel):
    """Inbound analytics event from frontend."""

    event_type: str = Field(..., min_length=1, max_length=100)
    event_data: Dict[str, Any] = Field(default_factory=dict)
    session_id: Optional[UUID] = None
    agent_type: Optional[str] = Field(default=None, max_length=50)


class AnalyticsEventOut(BaseModel):
    """Stored analytics event."""

    id: UUID
    event_type: str
    created_at: datetime


class AnalyticsStatsOut(BaseModel):
    """KPI stats for dashboard."""

    total: int
    by_type_24h: Dict[str, int]


class AnalyticsTopQuery(BaseModel):
    """Top user query text (from chat message events)."""

    text: str
    count: int


class AnalyticsStatsFullOut(AnalyticsStatsOut):
    """Extended stats with top queries."""

    top_queries: List[AnalyticsTopQuery] = Field(default_factory=list)
