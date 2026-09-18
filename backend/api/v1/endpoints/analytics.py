"""Analytics endpoints: event ingest + KPI stats (P8-S5)."""
from datetime import datetime, timedelta, timezone
from typing import Any, Dict

from fastapi import APIRouter, Depends, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from core.logging import get_logger
from db.database import get_db
from db.models.analytics_event import AnalyticsEvent
from schemas.analytics import (
    AnalyticsEventIn,
    AnalyticsEventOut,
    AnalyticsStatsFullOut,
    AnalyticsTopQuery,
)

router = APIRouter(prefix="/analytics", tags=["analytics"])
logger = get_logger(__name__)


@router.post(
    "/events",
    response_model=AnalyticsEventOut,
    status_code=status.HTTP_201_CREATED,
)
async def track_event(
    payload: AnalyticsEventIn,
    db: AsyncSession = Depends(get_db),
) -> Any:
    """Ingest a frontend analytics event (anonymous OK)."""
    event = AnalyticsEvent(
        event_type=payload.event_type,
        event_data=payload.event_data,
        session_id=payload.session_id,
        agent_type=payload.agent_type,
    )
    db.add(event)
    await db.commit()
    await db.refresh(event)
    return AnalyticsEventOut(
        id=event.id,
        event_type=event.event_type,
        created_at=event.created_at,
    )


@router.get("/stats", response_model=AnalyticsStatsFullOut)
async def event_stats(db: AsyncSession = Depends(get_db)) -> Any:
    """KPI stats: totals, per-type counts (24h), top queries (7d)."""
    total = (await db.execute(
        select(func.count()).select_from(AnalyticsEvent)
    )).scalar() or 0

    since_24h = datetime.now(timezone.utc) - timedelta(hours=24)
    rows = (await db.execute(
        select(AnalyticsEvent.event_type, func.count())
        .where(AnalyticsEvent.created_at >= since_24h)
        .group_by(AnalyticsEvent.event_type)
        .order_by(func.count().desc())
    )).all()
    by_type: Dict[str, int] = {r[0]: r[1] for r in rows}

    top_queries: list = []
    try:
        since_7d = datetime.now(timezone.utc) - timedelta(days=7)
        qrows = (await db.execute(
            select(
                func.coalesce(
                    AnalyticsEvent.event_data["text"].astext, ""
                ).label("q"),
                func.count(),
            )
            .where(AnalyticsEvent.event_type == "chat_message")
            .where(AnalyticsEvent.created_at >= since_7d)
            .group_by("q")
            .order_by(func.count().desc())
            .limit(10)
        )).all()
        top_queries = [
            AnalyticsTopQuery(text=r[0][:200], count=r[1])
            for r in qrows if r[0]
        ]
    except Exception as e:
        logger.warning("analytics_top_queries_failed", error=str(e))

    return AnalyticsStatsFullOut(
        total=total, by_type_24h=by_type, top_queries=top_queries
    )
