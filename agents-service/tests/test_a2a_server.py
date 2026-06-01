"""Integration tests for A2A server."""
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient


@pytest_asyncio.fixture
async def faq_client():
    """Test client for FAQ agent."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

    from agents.faq.main import app
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_faq_health(faq_client):
    r = await faq_client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert "faq" in data["agent"].lower()


@pytest.mark.asyncio
async def test_faq_agent_card(faq_client):
    r = await faq_client.get("/.well-known/agent.json")
    assert r.status_code == 200
    card = r.json()
    assert card["name"]
    assert len(card["skills"]) > 0
    assert "url" in card


@pytest.mark.asyncio
async def test_faq_root(faq_client):
    r = await faq_client.get("/")
    assert r.status_code == 200
    data = r.json()
    assert data["domain"] == "faq"


@pytest.mark.asyncio
async def test_faq_metrics(faq_client):
    r = await faq_client.get("/metrics")
    assert r.status_code == 200
    data = r.json()
    assert "agent" in data
    assert "tasks_total" in data
