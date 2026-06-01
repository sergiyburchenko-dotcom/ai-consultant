"""Faculty agent main entry point."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import uvicorn

from agents.base.a2a_server import A2AServer
from agents.faculty.agent import faculty_agent
from agents.faculty.card import FACULTY_CARD

FACULTY_CONFIG = {
    "host": "0.0.0.0",
    "port": 8103,
    "log_level": "INFO",
}


def create_app():
    server = A2AServer(
        agent=faculty_agent,
        card=FACULTY_CARD,
        host=FACULTY_CONFIG["host"],
        port=FACULTY_CONFIG["port"],
        log_level=FACULTY_CONFIG["log_level"],
    )

    @server.app.get("/", tags=["info"])
    async def root():
        return {
            "service": "faculty-agent",
            "agent": faculty_agent.name,
            "version": faculty_agent.version,
            "domain": "faculty",
        }

    return server.app


app = create_app()


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=FACULTY_CONFIG["host"],
        port=FACULTY_CONFIG["port"],
        log_level=FACULTY_CONFIG["log_level"].lower(),
    )
