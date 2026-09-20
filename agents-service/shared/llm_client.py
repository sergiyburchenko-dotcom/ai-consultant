"""LLM client (Ollama via OpenAI-compatible API)."""
import asyncio
import contextlib
import json
from collections.abc import AsyncGenerator
from typing import Any

import httpx

from shared.config import settings
from shared.logging import get_logger

logger = get_logger(__name__)


class LLMClient:
    """Async OpenAI-compatible LLM client."""

    def __init__(self):
        self.base_url = settings.LLM_BASE_URL.rstrip("/")
        self.model = settings.LLM_MODEL
        self.timeout = settings.LLM_TIMEOUT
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
                timeout=httpx.Timeout(self.timeout, connect=10.0),
                limits=httpx.Limits(max_connections=50, max_keepalive_connections=10),
            )
            self._loop = running
        return self._client

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None

    async def chat(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        tools: list[dict[str, Any]] | None = None,
        tool_choice: str | None = None,
        stream: bool = False,
        **kwargs,
    ):
        """Chat completion (non-streaming)."""
        payload = {
            "model": model or self.model,
            "messages": messages,
            "temperature": temperature or settings.LLM_TEMPERATURE,
            "max_tokens": max_tokens or settings.LLM_MAX_TOKENS,
            "stream": False,
        }
        if tools:
            payload["tools"] = tools
        if tool_choice:
            payload["tool_choice"] = tool_choice
        payload.update(kwargs)

        client = await self._get_client()
        r = await client.post("/v1/chat/completions", json=payload)
        r.raise_for_status()
        return r.json()

    async def chat_stream(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        **kwargs,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """Streaming chat completion (yields delta dicts)."""
        payload = {
            "model": model or self.model,
            "messages": messages,
            "temperature": temperature or settings.LLM_TEMPERATURE,
            "max_tokens": max_tokens or settings.LLM_MAX_TOKENS,
            "stream": True,
        }
        payload.update(kwargs)

        client = await self._get_client()

        async with client.stream("POST", "/v1/chat/completions", json=payload) as r:
            r.raise_for_status()
            async for line in r.aiter_lines():
                line = line.strip()
                if not line or not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    yield json.loads(data)
                except json.JSONDecodeError:
                    continue

    async def complete(self, prompt: str, **kwargs) -> dict[str, Any]:
        """Text completion (legacy)."""
        client = await self._get_client()
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            **kwargs,
        }
        r = await client.post("/v1/completions", json=payload)
        r.raise_for_status()
        return r.json()

    async def embed(self, text: str) -> list[float]:
        """Get embedding for text via OpenAI-compatible API."""
        try:
            client = await self._get_client()
            r = await client.post(
                "/v1/embeddings",
                json={"input": text, "model": settings.EMBEDDING_MODEL},
                timeout=30.0,
            )
            r.raise_for_status()
            return r.json()["data"][0]["embedding"]
        except Exception as e:
            logger.error("embed_failed", error=str(e))
            return [0.0] * settings.EMBEDDING_DIM

    async def health(self) -> bool:
        try:
            client = await self._get_client()
            r = await client.get("/health", timeout=5.0)
            return r.status_code == 200
        except Exception:
            return False


llm_client = LLMClient()
