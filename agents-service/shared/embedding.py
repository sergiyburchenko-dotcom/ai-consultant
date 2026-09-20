"""Embedding service (nomic-embed-text via Ollama/LiteLLM)."""
import asyncio
import contextlib
import math

import httpx

from shared.config import settings
from shared.logging import get_logger

logger = get_logger(__name__)


def _normalize(vec: list[float]) -> list[float]:
    """L2-normalize a vector to unit length."""
    norm = math.sqrt(sum(x * x for x in vec))
    if norm < 1e-9:
        return vec
    return [x / norm for x in vec]


class EmbeddingService:
    """Async client for embedding service."""

    def __init__(self):
        self.base_url = settings.EMBEDDING_BASE_URL.rstrip("/")
        self.model = settings.EMBEDDING_MODEL
        self.dim = settings.EMBEDDING_DIM
        self._client: httpx.AsyncClient | None = None
        self._loop: asyncio.AbstractEventLoop | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        # httpx clients bind to the creating event loop: recreate after restart
        try:
            running = asyncio.get_running_loop()
        except RuntimeError:
            running = None
        if (
            self._client is None
            or self._client.is_closed
            or (running is not None and self._loop is not None and running is not self._loop)
        ):
            if self._client is not None and not self._client.is_closed:
                with contextlib.suppress(Exception):
                    await self._client.aclose()
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=httpx.Timeout(30.0, connect=5.0),
                limits=httpx.Limits(max_connections=20),
            )
            self._loop = running
        return self._client

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    async def embed_text(self, text: str) -> list[float]:
        """Embed single text."""
        embeddings = await self.embed_texts([text])
        return embeddings[0]

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Embed multiple texts using OpenAI-compatible API (one at a time for Ollama compat)."""
        if not texts:
            return []

        embeddings = []
        for t in texts:
            try:
                client = await self._get_client()
                r = await client.post(
                    "/v1/embeddings",
                    json={"input": t, "model": self.model},
                )
                r.raise_for_status()
                emb = r.json()["data"][0]["embedding"]
                embeddings.append(_normalize(emb))
            except Exception as e:
                logger.error("embedding_failed", error=str(e))
                embeddings.append([0.0] * self.dim)
        return embeddings

    async def health(self) -> bool:
        try:
            client = await self._get_client()
            r = await client.get("/health", timeout=5.0)
            return r.status_code == 200
        except Exception:
            return False


embedding_service = EmbeddingService()
