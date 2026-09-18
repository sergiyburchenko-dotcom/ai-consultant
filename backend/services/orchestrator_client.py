"""Orchestrator client (A2A protocol)."""

import json
import uuid
from collections.abc import AsyncIterator
from typing import Any

from core.config import settings
from core.exceptions import AgentError
from core.logging import get_logger

from services.base_client import BaseHTTPClient

logger = get_logger(__name__)


class OrchestratorClient(BaseHTTPClient):
    """Client for A2A Orchestrator (Google ADK)."""

    def __init__(self):
        super().__init__(
            base_url=settings.ORCHESTRATOR_URL,
            timeout=float(settings.ORCHESTRATOR_TIMEOUT_SECONDS),
        )

    async def get_agent_card(self) -> dict[str, Any]:
        """Get orchestrator agent card."""
        try:
            response = await self.get("/.well-known/agent.json")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error("orchestrator_agent_card_failed", error=str(e))
            raise AgentError(f"Failed to get agent card: {e!s}") from e

    async def send_task(
        self,
        message: str,
        session_id: str,
        conversation_id: str | None = None,
        context: dict[str, Any] | None = None,
        user_id: str | None = None,
        language: str = "uk",
    ) -> dict[str, Any]:
        """Send a task to orchestrator (non-streaming, JSON-RPC)."""
        try:
            payload = {
                "jsonrpc": "2.0",
                "id": str(uuid.uuid4()),
                "method": "tasks/send",
                "params": {
                    "id": str(uuid.uuid4()),
                    "sessionId": session_id,
                    "conversationId": conversation_id,
                    "userId": user_id,
                    "message": {
                        "role": "user",
                        "parts": [{"type": "text", "text": message}],
                    },
                    "configuration": {
                        "language": language,
                        **(context or {}),
                    },
                },
            }

            response = await self.post(
                "/a2a/json-rpc",
                json=payload,
                headers={"Content-Type": "application/json"},
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error("orchestrator_send_task_failed", error=str(e))
            raise AgentError(f"Failed to send task: {e!s}") from e

    async def send_task_streaming(
        self,
        message: str,
        session_id: str,
        conversation_id: str | None = None,
        user_id: str | None = None,
        language: str = "uk",
    ) -> AsyncIterator[dict[str, Any]]:
        """Send a task with streaming (SSE)."""
        try:
            payload = {
                "jsonrpc": "2.0",
                "id": str(uuid.uuid4()),
                "method": "tasks/sendSubscribe",
                "params": {
                    "id": str(uuid.uuid4()),
                    "sessionId": session_id,
                    "conversationId": conversation_id,
                    "userId": user_id,
                    "message": {
                        "role": "user",
                        "parts": [{"type": "text", "text": message}],
                    },
                    "configuration": {"language": language},
                },
            }

            async with self._client.stream(
                "POST",
                "/a2a/json-rpc",
                json=payload,
                headers={
                    "Content-Type": "application/json",
                    "Accept": "text/event-stream",
                },
                timeout=None,
            ) as response:
                response.raise_for_status()
                current_event = ""
                async for line in response.aiter_lines():
                    if line.startswith("event: "):
                        current_event = line[7:].strip()
                    elif line.startswith("data: "):
                        data = line[6:]
                        try:
                            parsed = json.loads(data)
                            if current_event:
                                parsed["event"] = current_event
                            yield parsed
                            current_event = ""
                        except json.JSONDecodeError:
                            continue
        except Exception as e:
            logger.error(
                "orchestrator_streaming_failed",
                error_type=type(e).__name__,
                error=str(e),
            )
            raise AgentError(f"Streaming failed: {type(e).__name__}: {e!s}") from e

    async def get_task(self, task_id: str) -> dict[str, Any]:
        """Get task status."""
        try:
            response = await self.get(f"/tasks/{task_id}")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error("orchestrator_get_task_failed", error=str(e))
            raise AgentError(f"Failed to get task: {e!s}") from e

    async def cancel_task(self, task_id: str) -> dict[str, Any]:
        """Cancel running task."""
        try:
            response = await self.post(f"/tasks/{task_id}/cancel")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error("orchestrator_cancel_task_failed", error=str(e))
            raise AgentError(f"Failed to cancel task: {e!s}") from e


# Global client instance
orchestrator_client = OrchestratorClient()
