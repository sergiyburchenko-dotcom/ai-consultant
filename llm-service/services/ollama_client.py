"""Ollama HTTP client."""

import json
from collections.abc import AsyncIterator
from typing import Any

import httpx

from core.config import settings
from core.exceptions import (
    GenerationError,
    ModelLoadError,
    ModelNotFoundError,
    OllamaUnavailableError,
)
from core.logging import get_logger

logger = get_logger(__name__)


class OllamaClient:
    """Async HTTP client for Ollama API."""

    def __init__(self):
        self.base_url = settings.OLLAMA_HOST.rstrip("/")
        self.timeout = settings.OLLAMA_TIMEOUT
        self._client: httpx.AsyncClient | None = None

    async def connect(self) -> None:
        """Initialize HTTP client."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=httpx.Timeout(self.timeout, connect=10),
                limits=httpx.Limits(max_connections=20, max_keepalive_connections=5),
            )
            logger.info("ollama_client_connected", url=self.base_url)

    async def close(self) -> None:
        """Close HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None

    async def health_check(self) -> bool:
        """Check if Ollama is running."""
        try:
            if not self._client:
                await self.connect()
            response = await self._client.get("/")
            return response.status_code == 200
        except Exception as e:
            logger.warning("ollama_health_check_failed", error=str(e))
            return False

    # ===========================
    # Model Management
    # ===========================
    async def list_models(self) -> list[dict[str, Any]]:
        """List all available models."""
        try:
            if not self._client:
                await self.connect()
            response = await self._client.get("/api/tags")
            response.raise_for_status()
            data = response.json()
            return data.get("models", [])
        except Exception as e:
            logger.error("ollama_list_models_failed", error=str(e))
            raise OllamaUnavailableError(f"Failed to list models: {e!s}") from e

    async def show_model(self, model: str) -> dict[str, Any]:
        """Show model details."""
        try:
            if not self._client:
                await self.connect()
            response = await self._client.post(
                "/api/show",
                json={"name": model},
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                raise ModelNotFoundError(f"Model {model} not found") from e
            raise OllamaUnavailableError(f"Failed to show model: {e!s}") from e

    async def pull_model(
        self,
        model: str,
        insecure: bool = False,
        stream: bool = True,
    ) -> AsyncIterator[dict[str, Any]]:
        """Pull a model from registry (streaming)."""
        try:
            if not self._client:
                await self.connect()

            async with self._client.stream(
                "POST",
                "/api/pull",
                json={
                    "name": model,
                    "insecure": insecure,
                    "stream": stream,
                },
                timeout=None,
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line.strip():
                        try:
                            yield json.loads(line)
                        except json.JSONDecodeError:
                            continue
        except Exception as e:
            logger.error("ollama_pull_model_failed", model=model, error=str(e))
            raise ModelLoadError(f"Failed to pull model {model}: {e!s}") from e

    async def create_model(
        self,
        model: str,
        modelfile: str,
        stream: bool = True,
    ) -> AsyncIterator[dict[str, Any]]:
        """Create a model from Modelfile (streaming)."""
        try:
            if not self._client:
                await self.connect()

            async with self._client.stream(
                "POST",
                "/api/create",
                json={
                    "name": model,
                    "modelfile": modelfile,
                    "stream": stream,
                },
                timeout=None,
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line.strip():
                        try:
                            yield json.loads(line)
                        except json.JSONDecodeError:
                            continue
        except Exception as e:
            logger.error("ollama_create_model_failed", model=model, error=str(e))
            raise ModelLoadError(f"Failed to create model {model}: {e!s}") from e

    async def delete_model(self, model: str) -> bool:
        """Delete a model."""
        try:
            if not self._client:
                await self.connect()
            response = await self._client.delete(
                "/api/delete",
                json={"name": model},
            )
            response.raise_for_status()
            return True
        except Exception as e:
            logger.error("ollama_delete_model_failed", model=model, error=str(e))
            return False

    async def copy_model(self, source: str, destination: str) -> bool:
        """Copy a model."""
        try:
            if not self._client:
                await self.connect()
            response = await self._client.post(
                "/api/copy",
                json={"source": source, "destination": destination},
            )
            response.raise_for_status()
            return True
        except Exception as e:
            logger.error("ollama_copy_model_failed", error=str(e))
            return False

    # ===========================
    # Generation
    # ===========================
    async def generate(
        self,
        model: str,
        prompt: str,
        system: str | None = None,
        template: str | None = None,
        context: list[int] | None = None,
        options: dict[str, Any] | None = None,
        format: str | None = None,
        raw: bool = False,
        stream: bool = False,
        keep_alive: str | None = None,
    ) -> dict[str, Any]:
        """Generate completion (non-streaming)."""
        try:
            if not self._client:
                await self.connect()

            payload = {
                "model": model,
                "prompt": prompt,
                "system": system,
                "template": template,
                "context": context,
                "options": options or self._default_options(),
                "format": format,
                "raw": raw,
                "stream": False,
                "keep_alive": keep_alive or settings.OLLAMA_KEEP_ALIVE,
            }

            response = await self._client.post(
                "/api/generate",
                json=payload,
                timeout=settings.REQUEST_TIMEOUT,
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                raise ModelNotFoundError(f"Model {model} not found") from e
            raise GenerationError(f"Generation failed: {e!s}") from e
        except Exception as e:
            logger.error("ollama_generate_failed", error=str(e))
            raise GenerationError(f"Generation failed: {e!s}") from e

    async def generate_stream(
        self,
        model: str,
        prompt: str,
        system: str | None = None,
        template: str | None = None,
        context: list[int] | None = None,
        options: dict[str, Any] | None = None,
        format: str | None = None,
        raw: bool = False,
        keep_alive: str | None = None,
    ) -> AsyncIterator[dict[str, Any]]:
        """Generate completion (streaming)."""
        try:
            if not self._client:
                await self.connect()

            payload = {
                "model": model,
                "prompt": prompt,
                "system": system,
                "template": template,
                "context": context,
                "options": options or self._default_options(),
                "format": format,
                "raw": raw,
                "stream": True,
                "keep_alive": keep_alive or settings.OLLAMA_KEEP_ALIVE,
            }

            async with self._client.stream(
                "POST",
                "/api/generate",
                json=payload,
                timeout=None,
            ) as response:
                if response.status_code == 404:
                    raise ModelNotFoundError(f"Model {model} not found")
                response.raise_for_status()

                async for line in response.aiter_lines():
                    if line.strip():
                        try:
                            yield json.loads(line)
                        except json.JSONDecodeError:
                            continue
        except ModelNotFoundError:
            raise
        except Exception as e:
            logger.error("ollama_generate_stream_failed", error=str(e))
            raise GenerationError(f"Generation stream failed: {e!s}") from e

    async def chat(
        self,
        model: str,
        messages: list[dict[str, str]],
        options: dict[str, Any] | None = None,
        format: str | None = None,
        stream: bool = False,
        keep_alive: str | None = None,
    ) -> dict[str, Any]:
        """Chat completion (non-streaming)."""
        try:
            if not self._client:
                await self.connect()

            payload = {
                "model": model,
                "messages": messages,
                "options": options or self._default_options(),
                "format": format,
                "stream": False,
                "keep_alive": keep_alive or settings.OLLAMA_KEEP_ALIVE,
            }

            response = await self._client.post(
                "/api/chat",
                json=payload,
                timeout=settings.REQUEST_TIMEOUT,
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                raise ModelNotFoundError(f"Model {model} not found") from e
            raise GenerationError(f"Chat failed: {e!s}") from e
        except Exception as e:
            logger.error("ollama_chat_failed", error=str(e))
            raise GenerationError(f"Chat failed: {e!s}") from e

    async def chat_stream(
        self,
        model: str,
        messages: list[dict[str, str]],
        options: dict[str, Any] | None = None,
        format: str | None = None,
        keep_alive: str | None = None,
    ) -> AsyncIterator[dict[str, Any]]:
        """Chat completion (streaming)."""
        try:
            if not self._client:
                await self.connect()

            payload = {
                "model": model,
                "messages": messages,
                "options": options or self._default_options(),
                "format": format,
                "stream": True,
                "keep_alive": keep_alive or settings.OLLAMA_KEEP_ALIVE,
            }

            async with self._client.stream(
                "POST",
                "/api/chat",
                json=payload,
                timeout=None,
            ) as response:
                if response.status_code == 404:
                    raise ModelNotFoundError(f"Model {model} not found")
                response.raise_for_status()

                async for line in response.aiter_lines():
                    if line.strip():
                        try:
                            yield json.loads(line)
                        except json.JSONDecodeError:
                            continue
        except ModelNotFoundError:
            raise
        except Exception as e:
            logger.error("ollama_chat_stream_failed", error=str(e))
            raise GenerationError(f"Chat stream failed: {e!s}") from e

    # ===========================
    # Embeddings
    # ===========================
    async def embeddings(
        self,
        model: str,
        prompt: str | list[str],
        options: dict[str, Any] | None = None,
        keep_alive: str | None = None,
    ) -> dict[str, Any]:
        """Generate embeddings."""
        try:
            if not self._client:
                await self.connect()

            payload = {
                "model": model,
                "prompt": prompt,
            }
            if options:
                payload["options"] = options
            if keep_alive:
                payload["keep_alive"] = keep_alive

            response = await self._client.post(
                "/api/embeddings",
                json=payload,
                timeout=settings.REQUEST_TIMEOUT,
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                raise ModelNotFoundError(f"Embedding model {model} not found") from e
            raise GenerationError(f"Embeddings failed: {e!s}") from e
        except Exception as e:
            logger.error("ollama_embeddings_failed", error=str(e))
            raise GenerationError(f"Embeddings failed: {e!s}") from e

    # ===========================
    # Utilities
    # ===========================
    async def preload_model(self, model: str) -> None:
        """Preload model into GPU memory."""
        try:
            await self.generate(
                model=model,
                prompt="",
                keep_alive="-1",  # Keep forever
            )
            logger.info("model_preloaded", model=model)
        except Exception as e:
            logger.warning("model_preload_failed", model=model, error=str(e))

    async def unload_model(self, model: str) -> None:
        """Unload model from memory."""
        try:
            await self.generate(
                model=model,
                prompt="",
                keep_alive="0",  # Unload immediately
            )
            logger.info("model_unloaded", model=model)
        except Exception as e:
            logger.warning("model_unload_failed", model=model, error=str(e))

    def _default_options(self) -> dict[str, Any]:
        """Get default generation options."""
        return {
            "temperature": settings.LLM_TEMPERATURE,
            "top_p": settings.LLM_TOP_P,
            "top_k": settings.LLM_TOP_K,
            "num_ctx": settings.LLM_CONTEXT_LENGTH,
            "num_predict": settings.LLM_MAX_TOKENS,
            "repeat_penalty": settings.LLM_REPEAT_PENALTY,
            "num_gpu": settings.LLM_GPU_LAYERS,
            "seed": settings.LLM_SEED if settings.LLM_SEED > 0 else -1,
        }


# Global client instance
ollama_client = OllamaClient()
