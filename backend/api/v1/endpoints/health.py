"""Health check endpoints."""
from datetime import datetime
from typing import Any, Dict

from fastapi import APIRouter, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import Depends

from core.config import settings
from core.logging import get_logger
from db.database import get_db
from db.redis import get_redis
from schemas.base import HealthResponse
from services import (
    llm_client,
    stt_client,
    tts_client,
    avatar_client,
    orchestrator_client,
)

router = APIRouter(prefix="/health", tags=["health"])
logger = get_logger(__name__)


@router.get("/", response_model=HealthResponse)
async def health_check(db: AsyncSession = Depends(get_db)) -> HealthResponse:
    """Detailed health check of all dependencies."""
    services: Dict[str, Any] = {}

    # Database
    try:
        await db.execute(text("SELECT 1"))
        services["database"] = {"status": "up"}
    except Exception as e:
        services["database"] = {"status": "down", "error": str(e)}

    # Redis
    try:
        redis = await get_redis()
        await redis.ping()
        services["redis"] = {"status": "up"}
    except Exception as e:
        services["redis"] = {"status": "down", "error": str(e)}

    # LLM
    try:
        healthy = await llm_client.health_check()
        services["llm"] = {"status": "up" if healthy else "down"}
    except Exception as e:
        services["llm"] = {"status": "down", "error": str(e)}

    # STT
    try:
        healthy = await stt_client.health_check()
        services["stt"] = {"status": "up" if healthy else "down"}
    except Exception as e:
        services["stt"] = {"status": "down", "error": str(e)}

    # TTS
    try:
        healthy = await tts_client.health_check()
        services["tts"] = {"status": "up" if healthy else "down"}
    except Exception as e:
        services["tts"] = {"status": "down", "error": str(e)}

    # Avatar
    try:
        healthy = await avatar_client.health_check()
        services["avatar"] = {"status": "up" if healthy else "down"}
    except Exception as e:
        services["avatar"] = {"status": "down", "error": str(e)}

    # Orchestrator
    try:
        healthy = await orchestrator_client.health_check()
        services["orchestrator"] = {"status": "up" if healthy else "down"}
    except Exception as e:
        services["orchestrator"] = {"status": "down", "error": str(e)}

    # Overall status
    all_up = all(
        s.get("status") == "up" for s in services.values()
    )
    overall = "healthy" if all_up else "degraded"

    return HealthResponse(
        status=overall,
        version=settings.VERSION,
        environment=settings.ENVIRONMENT,
        timestamp=datetime.now(),
        services=services,
    )


@router.get("/live", status_code=status.HTTP_200_OK)
async def liveness() -> Dict[str, str]:
    """Liveness probe - just confirms the process is alive."""
    return {"status": "alive"}


@router.get("/ready", status_code=status.HTTP_200_OK)
async def readiness(db: AsyncSession = Depends(get_db)) -> Dict[str, str]:
    """Readiness probe - confirms critical dependencies are available."""
    try:
        await db.execute(text("SELECT 1"))
        redis = await get_redis()
        await redis.ping()
        return {"status": "ready"}
    except Exception:
        return {"status": "not_ready"}
