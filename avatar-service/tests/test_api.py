"""Integration tests for FastAPI app."""
import io
import sys
from pathlib import Path

import numpy as np
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient


@pytest_asyncio.fixture
async def client():
    """Create test client."""
    # Add path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

    from main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_root(client):
    r = await client.get("/")
    assert r.status_code == 200
    data = r.json()
    assert data["service"] == "avatar-service"
    assert "endpoints" in data


@pytest.mark.asyncio
async def test_health(client):
    r = await client.get("/api/v1/health/")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] in ("ok", "ready", "loading")
    assert "uptime_seconds" in data


@pytest.mark.asyncio
async def test_list_avatars(client):
    r = await client.get("/api/v1/avatars/")
    assert r.status_code == 200
    data = r.json()
    assert "avatars" in data
    assert "total" in data


@pytest.mark.asyncio
async def test_avatar_not_found(client):
    r = await client.get("/api/v1/avatars/nonexistent_xyz")
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_upload_invalid_format(client):
    r = await client.post(
        "/api/v1/avatars/",
        files={"image": ("test.txt", b"not an image", "text/plain")},
        data={"name": "Test"},
    )
    assert r.status_code == 415


@pytest.mark.asyncio
async def test_webrtc_create_session(client):
    r = await client.post(
        "/api/v1/webrtc/sessions?avatar_id=test",
        headers={"X-Internal-Token": "test"},
    )
    # May fail with 401 if INTERNAL_SERVICE_TOKEN is set, but shouldn't 500
    assert r.status_code in (200, 401)
