"""LLM client (Ollama via OpenAI-compatible API)."""
import asyncio
import json
import time
from typing import Any, AsyncGenerator, Dict, List, Optional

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
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=httpx.Timeout(self.timeout, connect=10.0),
                limits=httpx.Limits(max_connections=50, max_keepalive_connections=10),
            )
        return self._client

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None

    async def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_choice: Optional[str] = None,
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
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs,
    ) -> AsyncGenerator[Dict[str, Any], None]:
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

    async def complete(self, prompt: str, **kwargs) -> Dict[str, Any]:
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

    async def embed(self, text: str) -> List[float]:
        """Get embedding for text via OpenAI-compatible API."""
        try:
            client = await self._get_client()
            r = await client.post(
                f"{settings.EMBEDDING_BASE_URL}/v1/embeddings",
                json={"input": text, "model": settings.EMBEDDING_MODEL},
                timeout=30.0,
            )
            r.raise_for_status()
            return r.json()["data"][0]["embedding"]
        except Exception as e:
            logger.error("embed_failed", error=str(e))
            return [0.0] * settings.EMBEDDING_DIM

        # Fallback: use LLM-side embeddings endpoint
        try:
            client = await self._get_client()
            r = await client.post(
                "/v1/embeddings",
                json={"model": settings.EMBEDDING_MODEL, "input": text},
            )
            r.raise_for_status()
            return r.json()["data"][0]["embedding"]
        except Exception as e:
            logger.error("embed_failed", error=str(e))
            # Return zero vector as last resort
            return [0.0] * settings.EMBEDDING_DIM

    async def health(self) -> bool:
        try:
            client = await self._get_client()
            r = await client.get("/health", timeout=5.0)
            return r.status_code == 200
        except Exception:
            return False


llm_client = LLMClient()
