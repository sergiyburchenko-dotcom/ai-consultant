"""Redis connection."""
from typing import Optional

import redis.asyncio as aioredis

from core.config import settings
from core.logging import get_logger

logger = get_logger(__name__)

# Global Redis client
_redis_client: Optional[aioredis.Redis] = None


async def init_redis() -> aioredis.Redis:
    """Initialize Redis connection."""
    global _redis_client

    _redis_client = aioredis.from_url(
        settings.redis_url,
        max_connections=settings.REDIS_MAX_CONNECTIONS,
        decode_responses=True,
        socket_connect_timeout=5,
        socket_timeout=5,
    )

    # Test connection
    await _redis_client.ping()
    logger.info("redis_initialized", url=f"{settings.REDIS_HOST}:{settings.REDIS_PORT}")

    return _redis_client


async def get_redis() -> aioredis.Redis:
    """FastAPI dependency: get Redis client."""
    if _redis_client is None:
        await init_redis()
    return _redis_client


async def close_redis() -> None:
    """Close Redis connection."""
    global _redis_client
    if _redis_client:
        await _redis_client.close()
        _redis_client = None
        logger.info("redis_closed")


# ===========================
# Cache helpers
# ===========================
class CacheService:
    """Cache service wrapper."""

    def __init__(self, client: aioredis.Redis):
        self.client = client

    async def get(self, key: str) -> Optional[str]:
        return await self.client.get(key)

    async def set(
        self,
        key: str,
        value: str,
        ttl: Optional[int] = None,
    ) -> None:
        if ttl:
            await self.client.setex(key, ttl, value)
        else:
            await self.client.set(key, value)

    async def delete(self, key: str) -> None:
        await self.client.delete(key)

    async def delete_pattern(self, pattern: str) -> int:
        """Delete all keys matching pattern."""
        deleted = 0
        async for key in self.client.scan_iter(match=pattern):
            await self.client.delete(key)
            deleted += 1
        return deleted

    async def exists(self, key: str) -> bool:
        return bool(await self.client.exists(key))

    async def incr(self, key: str, amount: int = 1) -> int:
        return await self.client.incr(key, amount)

    async def expire(self, key: str, seconds: int) -> None:
        await self.client.expire(key, seconds)

    async def hset(self, name: str, key: str, value: str) -> None:
        await self.client.hset(name, key, value)

    async def hget(self, name: str, key: str) -> Optional[str]:
        return await self.client.hget(name, key)

    async def hgetall(self, name: str) -> dict:
        return await self.client.hgetall(name)
