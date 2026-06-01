"""LLM Service client (Ollama wrapper)."""
import json
from typing import Any, AsyncIterator, Dict, List, Optional

from core.config import settings
from core.exceptions import AgentError, ServiceUnavailableError
from core.logging import get_logger
from services.base_client import BaseHTTPClient

logger = get_logger(__name__)


class LLMClient(BaseHTTPClient):
    """Client for LLM Service (Ollama + FastAPI wrapper)."""

    def __init__(self):
        super().__init__(
            base_url=settings.LLM_SERVICE_URL,
            timeout=float(settings.LLM_TIMEOUT_SECONDS),
        )

    async def generate(
        self,
        prompt: str,
        model: Optional[str] = None,
        system: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        context: Optional[List[int]] = None,
        stop: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Generate completion (non-streaming)."""
        try:
            response = await self.post(
                "/v1/generate",
                json={
                    "prompt": prompt,
                    "model": model or settings.LLM_DEFAULT_MODEL,
                    "system": system,
                    "temperature": temperature or settings.LLM_TEMPERATURE,
                    "max_tokens": max_tokens or settings.LLM_MAX_TOKENS,
                    "context": context,
                    "stop": stop,
                    "stream": False,
                },
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error("llm_generate_failed", error=str(e))
            raise AgentError(f"LLM generation failed: {str(e)}")

    async def generate_stream(
        self,
        prompt: str,
        model: Optional[str] = None,
        system: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        stop: Optional[List[str]] = None,
    ) -> AsyncIterator[str]:
        """Generate completion (streaming)."""
        try:
            async with self._client.stream(
                "POST",
                "/v1/generate",
                json={
                    "prompt": prompt,
                    "model": model or settings.LLM_DEFAULT_MODEL,
                    "system": system,
                    "temperature": temperature or settings.LLM_TEMPERATURE,
                    "max_tokens": max_tokens or settings.LLM_MAX_TOKENS,
                    "stop": stop,
                    "stream": True,
                },
                timeout=None,
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line.strip():
                        try:
                            data = json.loads(line)
                            if "response" in data:
                                yield data["response"]
                        except json.JSONDecodeError:
                            continue
        except Exception as e:
            logger.error("llm_stream_failed", error=str(e))
            raise AgentError(f"LLM streaming failed: {str(e)}")

    async def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Chat completion (OpenAI-compatible)."""
        try:
            response = await self.post(
                "/v1/chat/completions",
                json={
                    "model": model or settings.LLM_DEFAULT_MODEL,
                    "messages": messages,
                    "temperature": temperature or settings.LLM_TEMPERATURE,
                    "max_tokens": max_tokens or settings.LLM_MAX_TOKENS,
                    "stream": False,
                },
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error("llm_chat_failed", error=str(e))
            raise AgentError(f"LLM chat failed: {str(e)}")

    async def chat_stream(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> AsyncIterator[Dict[str, Any]]:
        """Chat completion (streaming, OpenAI-compatible)."""
        try:
            async with self._client.stream(
                "POST",
                "/v1/chat/completions",
                json={
                    "model": model or settings.LLM_DEFAULT_MODEL,
                    "messages": messages,
                    "temperature": temperature or settings.LLM_TEMPERATURE,
                    "max_tokens": max_tokens or settings.LLM_MAX_TOKENS,
                    "stream": True,
                },
                timeout=None,
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        line = line[6:]
                        if line.strip() == "[DONE]":
                            break
                        try:
                            chunk = json.loads(line)
                            if chunk.get("choices"):
                                yield chunk
                        except json.JSONDecodeError:
                            continue
        except Exception as e:
            logger.error("llm_chat_stream_failed", error=str(e))
            raise AgentError(f"LLM chat streaming failed: {str(e)}")

    async def embeddings(
        self,
        text: str | List[str],
        model: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Get text embeddings."""
        try:
            response = await self.post(
                "/v1/embeddings",
                json={
                    "input": text,
                    "model": model or "bge-m3",
                },
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error("llm_embeddings_failed", error=str(e))
            raise AgentError(f"LLM embeddings failed: {str(e)}")

    async def list_models(self) -> List[str]:
        """List available models."""
        try:
            response = await self.get("/v1/models")
            response.raise_for_status()
            data = response.json()
            return [m["id"] for m in data.get("data", [])]
        except Exception as e:
            logger.error("llm_list_models_failed", error=str(e))
            return []


# Global client instance
llm_client = LLMClient()
