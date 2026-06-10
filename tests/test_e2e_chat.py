"""End-to-end test: full chat flow with orchestrator."""
import time

import httpx
import pytest

from tests.conftest import SERVICES


def is_service_up(url):
    try:
        r = httpx.get(url, timeout=3)
        return r.status_code < 500
    except Exception:
        return False


@pytest.mark.asyncio
async def test_backend_health():
    """Test backend health endpoint."""
    if not is_service_up(f"{SERVICES['backend']}/api/v1/health/"):
        pytest.skip("Backend not running")

    async with httpx.AsyncClient(timeout=10.0) as c:
        r = await c.get(f"{SERVICES['backend']}/api/v1/health/")
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "healthy"


@pytest.mark.asyncio
async def test_backend_chat():
    """Test backend chat endpoint."""
    if not is_service_up(f"{SERVICES['backend']}/api/v1/health/"):
        pytest.skip("Backend not running")

    async with httpx.AsyncClient(timeout=60.0) as c:
        r = await c.post(
            f"{SERVICES['backend']}/api/v1/chat/chat/",
            json={"message": "Привіт"},
            headers={"Content-Type": "application/json"},
        )
        assert r.status_code == 200
        data = r.json()
        assert "content" in data or "response" in data or "text" in data or "message" in data
        text = data.get("content") or data.get("response") or data.get("text") or data.get("message", "")
        print(f"✓ Chat response: {text[:200]}")
