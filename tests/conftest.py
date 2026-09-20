"""Shared test fixtures for integration tests."""
import os

import httpx
import pytest
import pytest_asyncio

# All URLs go through nginx proxy on localhost:80
BASE_URL = os.getenv("BASE_URL", "http://localhost")

SERVICES = {
    "backend": f"{BASE_URL}",
    "orchestrator": f"{BASE_URL}",
    "avatar": f"{BASE_URL}/avatar",
    "stt": f"{BASE_URL}/stt",
    "tts": f"{BASE_URL}/tts",
    "llm": "http://localhost:8004",
    "ollama": "http://localhost:8004",
    "chromadb": "http://localhost:8000",
    "prometheus": "http://localhost:9090",
    "grafana": "http://localhost:3001",
    "alertmanager": "http://localhost:9093",
}

INTERNAL_TOKEN = os.getenv(
    "INTERNAL_SERVICE_TOKEN",
    "6277942464a91f94b34a88bbd58bb8689cb70b6c26e4dfa6f482dd9825df82af",
)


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


def is_service_up(url: str, timeout: float = 3.0) -> bool:
    try:
        r = httpx.get(url, timeout=timeout)
        return r.status_code < 500
    except Exception:
        return False


def require_services(*service_names: str):
    for name in service_names:
        url = SERVICES.get(name)
        if not url:
            pytest.skip(f"Unknown service: {name}")
        if not is_service_up(url):
            pytest.skip(f"Service '{name}' is not reachable at {url}")
