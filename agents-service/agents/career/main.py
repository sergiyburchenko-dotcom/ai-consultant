"""Career agent main entry point."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import uvicorn

from agents.base.a2a_server import A2AServer
from agents.career.agent import career_agent
from agents.career.card import CAREER_CARD

CAREER_CONFIG = {
    "host": "0.0.0.0",
    "port": 8104,
    "log_level": "INFO",
}


def create_app():
    server = A2AServer(
        agent=career_agent,
        card=CAREER_CARD,
        host=CAREER_CONFIG["host"],
        port=CAREER_CONFIG["port"],
        log_level=CAREER_CONFIG["log_level"],
    )

    @server.app.get("/", tags=["info"])
    async def root():
        return {
            "service": "career-agent",
            "agent": career_agent.name,
            "version": career_agent.version,
            "domain": "career",
        }

    return server.app


app = create_app()


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=CAREER_CONFIG["host"],
        port=CAREER_CONFIG["port"],
        log_level=CAREER_CONFIG["log_level"].lower(),
    )
