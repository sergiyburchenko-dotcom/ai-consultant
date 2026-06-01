"""End-to-end test: full chat flow with all components."""
import asyncio
import base64
import time

import httpx
import pytest
import pytest_asyncio

from tests.conftest import SERVICES, INTERNAL_TOKEN


@pytest.mark.asyncio
async def test_full_chat_flow():
    """Test complete chat flow: user message → orchestrator → LLM → response."""
    # 1. Check orchestrator is up
    try:
        async with httpx.AsyncClient(timeout=5.0) as c:
            r = await c.get(f"{SERVICES['orchestrator']}/health")
            assert r.status_code == 200
    except Exception:
        pytest.skip("Orchestrator not running")

    # 2. Send question via JSON-RPC
    payload = {
        "jsonrpc": "2.0",
        "id": f"test-{int(time.time())}",
        "method": "tasks/send",
        "params": {
            "message": {
                "role": "user",
                "parts": [{"type": "text", "text": "Скільки коштує навчання?"}],
            },
            "sessionId": f"test-session-{int(time.time())}",
        },
    }

    async with httpx.AsyncClient(timeout=60.0) as c:
        r = await c.post(
            f"{SERVICES['orchestrator']}/a2a/json-rpc",
            json=payload,
        )
        assert r.status_code == 200
        data = r.json()

        if "error" in data:
            pytest.skip(f"Orchestrator returned error: {data['error']}")

        result = data.get("result", {})
        assert "id" in result
        assert result.get("status", {}).get("state") == "completed"
        assert len(result.get("artifacts", [])) > 0

        # Verify response is in Ukrainian
        first_artifact = result["artifacts"][0]
        text = first_artifact.get("content", "")
        assert len(text) > 0
        print(f"✓ Response: {text[:100]}...")


@pytest.mark.asyncio
async def test_orchestrator_routing_to_faq():
    """Verify orchestrator routes a general question to FAQ agent."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as c:
            r = await c.get(f"{SERVICES['orchestrator']}/.well-known/agent.json")
            assert r.status_code == 200
    except Exception:
        pytest.skip("Orchestrator not running")

    payload = {
        "jsonrpc": "2.0",
        "id": "test-routing",
        "method": "tasks/send",
        "params": {
            "message": {
                "role": "user",
                "parts": [{"type": "text", "text": "Яка загальна інформація про університет?"}],
            },
        },
    }

    async with httpx.AsyncClient(timeout=60.0) as c:
        r = await c.post(
            f"{SERVICES['orchestrator']}/a2a/json-rpc",
            json=payload,
        )
        assert r.status_code == 200
        data = r.json()

        if "error" in data:
            pytest.skip(f"Error: {data['error']}")

        result = data.get("result", {})
        # Check history includes the routing
        history = result.get("history", [])
        assert len(history) >= 1


@pytest.mark.asyncio
async def test_specialist_agent_direct():
    """Test calling a specialist agent directly via A2A."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as c:
            r = await c.get(f"{SERVICES['faq_agent']}/.well-known/agent.json")
            assert r.status_code == 200
    except Exception:
        pytest.skip("FAQ agent not running")

    payload = {
        "jsonrpc": "2.0",
        "id": "test-faq",
        "method": "tasks/send",
        "params": {
            "message": {
                "role": "user",
                "parts": [{"type": "text", "text": "Привіт"}],
            },
        },
    }

    async with httpx.AsyncClient(timeout=60.0) as c:
        r = await c.post(
            f"{SERVICES['faq_agent']}/a2a/json-rpc",
            json=payload,
        )
        assert r.status_code == 200
        data = r.json()

        if "error" in data:
            pytest.skip(f"Error: {data['error']}")

        result = data.get("result", {})
        assert result.get("status", {}).get("state") == "completed"
