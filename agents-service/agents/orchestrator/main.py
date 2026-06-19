"""Orchestrator main entry point."""
import asyncio
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from agents.base.a2a_server import A2AServer
from agents.orchestrator.agent import orchestrator_agent
from agents.orchestrator.card import ORCHESTRATOR_CARD
from agents.orchestrator.config import ORCHESTRATOR_CONFIG
from agents.orchestrator.coordinator import multi_agent_coordinator
from shared.config import settings
from shared.llm_client import llm_client
from shared.logging import configure_logging, get_logger

configure_logging(settings.LOG_LEVEL, settings.LOG_FORMAT)
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown."""
    logger.info("orchestrator_starting", port=ORCHESTRATOR_CONFIG["port"])

    # Discover specialist agents on startup
    try:
        cards = await multi_agent_coordinator.discover_all()
        logger.info("agents_discovered", count=len(cards))
    except Exception as e:
        logger.warning("agent_discovery_error", error=str(e))

    yield

    logger.info("orchestrator_shutting_down")
    await multi_agent_coordinator.close_all()
    await llm_client.close()


def create_app() -> FastAPI:
    """Build orchestrator A2A server."""
    server = A2AServer(
        agent=orchestrator_agent,
        card=ORCHESTRATOR_CARD,
        host=ORCHESTRATOR_CONFIG["host"],
        port=ORCHESTRATOR_CONFIG["port"],
        log_level=ORCHESTRATOR_CONFIG["log_level"],
    )

    # Add custom endpoints on top of A2A server
    cors_origins = os.environ.get("CORS_ORIGINS", "http://localhost:3000,http://localhost").split(",")
    server.app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["*"],
    )

    # Add lifespan
    server.app.router.lifespan_context = lifespan

    @server.app.get("/", tags=["info"])
    async def root():
        return {
            "service": "orchestrator",
            "agent": orchestrator_agent.name,
            "version": orchestrator_agent.version,
            "endpoints": {
                "agent_card": "/.well-known/agent.json",
                "json_rpc": "/a2a/json-rpc",
                "health": "/health",
            },
        }

    @server.app.post("/orchestrate", tags=["orchestration"])
    async def orchestrate(request: dict):
        """Direct orchestration endpoint (non-A2A)."""
        from shared.a2a.message import A2AMessage
        from agents.base.agent import AgentContext

        message_text = request.get("message", "")
        session_id = request.get("session_id")

        message = A2AMessage.user_text(message_text)
        context = AgentContext(session_id=session_id or "default")

        response = await orchestrator_agent.run(message, context)
        return {
            "response": response.text_content(),
            "agent": response.metadata.get("agent"),
            "metadata": response.metadata,
        }

    return server.app


app = create_app()


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=ORCHESTRATOR_CONFIG["host"],
        port=ORCHESTRATOR_CONFIG["port"],
        log_level=ORCHESTRATOR_CONFIG["log_level"].lower(),
    )
