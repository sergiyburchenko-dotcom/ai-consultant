"""HTTP client for inter-service communication."""
import asyncio
from typing import Any, Dict, Optional

import httpx

from shared.config import settings
from shared.logging import get_logger

logger = get_logger(__name__)


class HTTPClient:
    """Async HTTP client with retries and auth."""

    def __init__(
        self,
        base_url: str = "",
        timeout: float = 30.0,
        max_retries: int = 3,
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=httpx.Timeout(self.timeout, connect=5.0),
                limits=httpx.Limits(max_connections=50, max_keepalive_connections=10),
                headers={
                    "X-Internal-Token": settings.INTERNAL_SERVICE_TOKEN,
                    "User-Agent": "agents-service/1.0",
                },
            )
        return self._client

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    async def get(self, path: str, **kwargs) -> Dict[str, Any]:
        return await self._request("GET", path, **kwargs)

    async def post(self, path: str, **kwargs) -> Dict[str, Any]:
        return await self._request("POST", path, **kwargs)

    async def put(self, path: str, **kwargs) -> Dict[str, Any]:
        return await self._request("PUT", path, **kwargs)

    async def delete(self, path: str, **kwargs) -> Dict[str, Any]:
        return await self._request("DELETE", path, **kwargs)

    async def _request(
        self,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        json: Any = None,
        headers: Optional[Dict[str, str]] = None,
        timeout: Optional[float] = None,
        **kwargs,
    ) -> Dict[str, Any]:
        last_exc = None
        for attempt in range(1, self.max_retries + 1):
            try:
                client = await self._get_client()
                r = await client.request(
                    method,
                    path,
                    params=params,
                    json=json,
                    headers=headers,
                    timeout=timeout or self.timeout,
                    **kwargs,
                )
                r.raise_for_status()
                return r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
            except (httpx.HTTPError, asyncio.TimeoutError) as e:
                last_exc = e
                if attempt < self.max_retries:
                    wait = min(2 ** attempt, 10)
                    logger.warning(
                        "http_retry",
                        method=method,
                        path=path,
                        attempt=attempt,
                        error=str(e),
                        wait_seconds=wait,
                    )
                    await asyncio.sleep(wait)
                else:
                    logger.error(
                        "http_failed",
                        method=method,
                        path=path,
                        attempts=attempt,
                        error=str(e),
                    )
        raise last_exc or RuntimeError(f"Request failed: {method} {path}")
