"""Shared test fixtures for integration tests."""
import asyncio
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, Optional

import httpx
import pytest
import pytest_asyncio

# Service endpoints (override with env vars)
SERVICES = {
    "backend": os.getenv("BACKEND_URL", "http://localhost:8000"),
    "orchestrator": os.getenv("ORCHESTRATOR_URL", "http://localhost:8000"),
    "avatar": os.getenv("AVATAR_URL", "http://localhost:8001"),
    "stt": os.getenv("STT_URL", "http://localhost:8002"),
    "tts": os.getenv("TTS_URL", "http://localhost:8003"),
    "llm": os.getenv("LLM_URL", "http://localhost:8004"),
    "embedding": os.getenv("EMBEDDING_URL", "http://localhost:8006"),
    "chromadb": os.getenv("CHROMA_URL", "http://localhost:8000"),  # ChromaDB default
    "faq_agent": "http://localhost:8101",
    "admission_agent": "http://localhost:8102",
    "faculty_agent": "http://localhost:8103",
    "career_agent": "http://localhost:8104",
    "documents_agent": "http://localhost:8105",
}

INTERNAL_TOKEN = os.getenv("INTERNAL_SERVICE_TOKEN", "test-token")


@pytest_asyncio.fixture
async def http_client():
    async with httpx.AsyncClient(timeout=30.0) as c:
        yield c


@pytest_asyncio.fixture
async def authenticated_client():
    async with httpx.AsyncClient(
        timeout=30.0,
        headers={"X-Internal-Token": INTERNAL_TOKEN},
    ) as c:
        yield c


def is_service_up(url: str, timeout: float = 2.0) -> bool:
    """Check if service is reachable."""
    try:
        r = httpx.get(url, timeout=timeout)
        return r.status_code < 500
    except Exception:
        return False


def require_services(*service_names: str):
    """Skip test if any of the named services is not reachable."""
    for name in service_names:
        url = SERVICES.get(name)
        if not url:
            pytest.skip(f"Unknown service: {name}")
        if not is_service_up(f"{url}/health"):
            pytest.skip(f"Service '{name}' is not reachable at {url}")
