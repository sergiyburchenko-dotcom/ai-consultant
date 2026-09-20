"""Admission agent main entry point."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import uvicorn

from agents.admission.agent import admission_agent
from agents.admission.card import ADMISSION_CARD
from agents.base.a2a_server import A2AServer

ADMISSION_CONFIG = {
    "host": "0.0.0.0",
    "port": 8102,
    "log_level": "INFO",
}


def create_app():
    server = A2AServer(
        agent=admission_agent,
        card=ADMISSION_CARD,
        host=ADMISSION_CONFIG["host"],
        port=ADMISSION_CONFIG["port"],
        log_level=ADMISSION_CONFIG["log_level"],
    )

    @server.app.get("/", tags=["info"])
    async def root():
        return {
            "service": "admission-agent",
            "agent": admission_agent.name,
            "version": admission_agent.version,
            "domain": "admission",
        }

    return server.app


app = create_app()


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=ADMISSION_CONFIG["host"],
        port=ADMISSION_CONFIG["port"],
        log_level=ADMISSION_CONFIG["log_level"].lower(),
    )
