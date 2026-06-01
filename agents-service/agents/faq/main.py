"""FAQ agent main entry point."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import uvicorn
from fastapi import FastAPI

from agents.base.a2a_server import A2AServer
from agents.faq.agent import faq_agent
from agents.faq.card import FAQ_CARD
from shared.config import settings

FAQ_CONFIG = {
    "host": "0.0.0.0",
    "port": 8101,
    "log_level": "INFO",
}


def create_app() -> FastAPI:
    server = A2AServer(
        agent=faq_agent,
        card=FAQ_CARD,
        host=FAQ_CONFIG["host"],
        port=FAQ_CONFIG["port"],
        log_level=FAQ_CONFIG["log_level"],
    )

    @server.app.get("/", tags=["info"])
    async def root():
        return {
            "service": "faq-agent",
            "agent": faq_agent.name,
            "version": faq_agent.version,
            "domain": "faq",
        }

    return server.app


app = create_app()


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=FAQ_CONFIG["host"],
        port=FAQ_CONFIG["port"],
        log_level=FAQ_CONFIG["log_level"].lower(),
    )
