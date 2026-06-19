"""Multi-agent coordinator — calls specialist agents via A2A."""
import asyncio
import json
import time
from typing import Any, Dict, List, Optional

import httpx

from shared.a2a.message import A2AMessage, Role
from shared.a2a.task import TaskState
from shared.config import settings
from shared.http_client import HTTPClient
from shared.logging import get_logger
from agents.orchestrator.config import AgentEndpoint

logger = get_logger(__name__)


class MultiAgentCoordinator:
    """
    Coordinates calls to multiple specialist agents.

    Responsibilities:
    - Send messages to specialist agents via A2A JSON-RPC
    - Aggregate results from multiple agents (if needed)
    - Handle timeouts and retries
    - Stream responses back to client
    """

    def __init__(self):
        self._clients: Dict[str, HTTPClient] = {}
        self._agent_cards: Dict[str, Dict] = {}

    def _get_client(self, agent_url: str) -> HTTPClient:
        if agent_url not in self._clients:
            self._clients[agent_url] = HTTPClient(
                base_url=agent_url,
                timeout=settings.AGENT_TIMEOUT,
            )
        return self._clients[agent_url]

    async def discover_agent(self, agent_url: str) -> Optional[Dict]:
        """Fetch Agent Card from /.well-known/agent.json"""
        try:
            client = httpx.AsyncClient(timeout=5.0)
            r = await client.get(f"{agent_url}/.well-known/agent.json")
            await client.aclose()
            if r.status_code == 200:
                card = r.json()
                self._agent_cards[agent_url] = card
                return card
        except Exception as e:
            logger.warning("agent_discovery_failed", url=agent_url, error=str(e))
        return None

    async def discover_all(self) -> Dict[str, Dict]:
        """Discover all configured specialist agents."""
        from agents.orchestrator.config import SPECIALIST_AGENTS

        urls = [a.url for a in SPECIALIST_AGENTS]
        cards = await asyncio.gather(
            *[self.discover_agent(url) for url in urls],
            return_exceptions=True,
        )
        for agent, card in zip(SPECIALIST_AGENTS, cards):
            if isinstance(card, dict):
                self._agent_cards[agent.url] = card
                logger.info("agent_discovered", domain=agent.domain, name=card.get("name"))
        return self._agent_cards

    async def call_agent(
        self,
        agent: AgentEndpoint,
        message: str,
        session_id: Optional[str] = None,
        context: Optional[Dict] = None,
    ) -> Dict[str, Any]:
        """
        Call a specialist agent via A2A JSON-RPC.

        Returns the task result.
        """
        client = self._get_client(agent.url)

        # Build A2A message
        a2a_message = A2AMessage.user_text(message, metadata=context or {})

        # JSON-RPC request
        request_id = f"req-{int(time.time() * 1000)}"
        payload = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": "tasks/send",
            "params": {
                "message": a2a_message.model_dump(),
                "sessionId": session_id,
            },
        }

        start = time.time()
        try:
            response = await client.post("/a2a/json-rpc", json=payload)
            elapsed = time.time() - start

            if "error" in response and response["error"] is not None:
                err = response["error"]
                return {
                    "success": False,
                    "error": err.get("message", "Unknown error") if isinstance(err, dict) else str(err),
                    "agent": agent.domain,
                    "elapsed": elapsed,
                }

            result = response.get("result", {})
            artifacts = result.get("artifacts", [])
            text = ""
            for a in artifacts:
                if a.get("type") == "text":
                    text += a.get("content", "")

            status = result.get("status", {})
            state = status.get("state", "unknown")

            return {
                "success": state == "completed",
                "agent": agent.domain,
                "text": text,
                "state": state,
                "elapsed": elapsed,
                "task_id": result.get("id"),
            }

        except Exception as e:
            elapsed = time.time() - start
            logger.error(
                "agent_call_failed",
                agent=agent.domain,
                error=str(e),
                elapsed=elapsed,
            )
            return {
                "success": False,
                "error": str(e),
                "agent": agent.domain,
                "elapsed": elapsed,
            }

    async def call_agent_streaming(
        self,
        agent: AgentEndpoint,
        message: str,
        session_id: Optional[str] = None,
        context: Optional[Dict] = None,
    ):
        """
        Call a specialist agent via A2A tasks/sendSubscribe (streaming).

        Yields content deltas as they arrive.
        """
        a2a_message = A2AMessage.user_text(message, metadata=context or {})

        payload = {
            "jsonrpc": "2.0",
            "id": f"req-{int(time.time() * 1000)}",
            "method": "tasks/sendSubscribe",
            "params": {
                "message": a2a_message.model_dump(),
                "sessionId": session_id,
            },
        }

        import httpx
        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream(
                "POST",
                f"{agent.url}/a2a/json-rpc",
                json=payload,
            ) as resp:
                async for line in resp.aiter_lines():
                    line = line.strip()
                    if not line:
                        continue
                    if line.startswith("event: "):
                        event_type = line[7:]
                    elif line.startswith("data: "):
                        data_str = line[6:]
                        try:
                            data = json.loads(data_str)
                        except json.JSONDecodeError:
                            continue

                        if event_type == "content":
                            yield {
                                "type": "content",
                                "text": data.get("text", ""),
                                "accumulated": data.get("accumulated", ""),
                            }
                        elif event_type == "status":
                            status = data.get("status", {})
                            if status.get("state") == "completed":
                                artifacts = data.get("artifacts", [])
                                full_text = ""
                                for a in artifacts:
                                    if a.get("type") == "text":
                                        full_text += a.get("content", "")
                                msg_meta = status.get("message", {}).get("metadata", {})
                                yield {
                                    "type": "final",
                                    "text": full_text,
                                    "agent": msg_meta.get("agent", agent.domain),
                                    "sources": data.get("metadata", {}).get("sources", []),
                                }
                        elif event_type == "done":
                            yield {
                                "type": "done",
                                "response": data.get("response", ""),
                            }
                            return

    async def call_agents_parallel(
        self,
        agents: List[AgentEndpoint],
        message: str,
        session_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Call multiple agents in parallel and return all results."""
        tasks = [
            self.call_agent(agent, message, session_id)
            for agent in agents
        ]
        return await asyncio.gather(*tasks, return_exceptions=False)

    async def close_all(self):
        for client in self._clients.values():
            await client.close()


multi_agent_coordinator = MultiAgentCoordinator()
