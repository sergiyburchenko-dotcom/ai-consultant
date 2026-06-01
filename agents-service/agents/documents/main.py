"""Documents agent main entry point."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import uvicorn

from agents.base.a2a_server import A2AServer
from agents.documents.agent import documents_agent
from agents.documents.card import DOCUMENTS_CARD

DOCUMENTS_CONFIG = {
    "host": "0.0.0.0",
    "port": 8105,
    "log_level": "INFO",
}


def create_app():
    server = A2AServer(
        agent=documents_agent,
        card=DOCUMENTS_CARD,
        host=DOCUMENTS_CONFIG["host"],
        port=DOCUMENTS_CONFIG["port"],
        log_level=DOCUMENTS_CONFIG["log_level"],
    )

    @server.app.get("/", tags=["info"])
    async def root():
        return {
            "service": "documents-agent",
            "agent": documents_agent.name,
            "version": documents_agent.version,
            "domain": "documents",
        }

    return server.app


app = create_app()


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=DOCUMENTS_CONFIG["host"],
        port=DOCUMENTS_CONFIG["port"],
        log_level=DOCUMENTS_CONFIG["log_level"].lower(),
    )
