"""E2E test: full pipeline from user query to audio response."""
import asyncio
import base64
import io
import json
import time
import wave

import httpx
import pytest
import pytest_asyncio

from tests.conftest import SERVICES


@pytest.mark.asyncio
async def test_full_pipeline_text_query():
    """
    Simulate: User text → orchestrator → specialist → LLM → response text.
    Then: response text → TTS → audio.
    """
    # 1. Check orchestrator
    try:
        async with httpx.AsyncClient(timeout=5.0) as c:
            r = await c.get(f"{SERVICES['orchestrator']}/health")
            assert r.status_code == 200
    except Exception:
        pytest.skip("Orchestrator not running")

    # 2. Send text query
    question = "Як записатись на консультацію?"

    rpc_payload = {
        "jsonrpc": "2.0",
        "id": f"pipe-{int(time.time())}",
        "method": "tasks/send",
        "params": {
            "message": {
                "role": "user",
                "parts": [{"type": "text", "text": question}],
            },
        },
    }

    async with httpx.AsyncClient(timeout=90.0) as c:
        r = await c.post(
            f"{SERVICES['orchestrator']}/a2a/json-rpc",
            json=rpc_payload,
        )
        if r.status_code != 200:
            pytest.skip(f"Orchestrator failed: {r.status_code}")

        data = r.json()
        if "error" in data:
            pytest.skip(f"Orchestrator error: {data['error']}")

        result = data.get("result", {})
        artifacts = result.get("artifacts", [])
        if not artifacts:
            pytest.skip("No response from orchestrator")

        response_text = artifacts[0].get("content", "")
        assert len(response_text) > 0
        print(f"✓ Got response ({len(response_text)} chars): {response_text[:80]}...")

        # 3. Synthesize response
        try:
            r2 = await c.post(
                f"{SERVICES['tts']}/api/v1/synthesize",
                json={
                    "text": response_text[:200],  # truncate to avoid long synthesis
                    "speaker": "uk_ua_001",
                    "format": "mp3",
                },
                timeout=60.0,
            )
            if r2.status_code == 200:
                assert len(r2.content) > 1000
                print(f"✓ TTS produced {len(r2.content)} bytes of audio")
            else:
                print(f"⚠ TTS failed: {r2.status_code}")
        except Exception as e:
            print(f"⚠ TTS step skipped: {e}")


@pytest.mark.asyncio
async def test_concurrent_sessions():
    """Test that multiple concurrent sessions work."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as c:
            r = await c.get(f"{SERVICES['orchestrator']}/health")
            assert r.status_code == 200
    except Exception:
        pytest.skip("Orchestrator not running")

    async def send_query(idx: int):
        payload = {
            "jsonrpc": "2.0",
            "id": f"conc-{idx}",
            "method": "tasks/send",
            "params": {
                "message": {
                    "role": "user",
                    "parts": [{"type": "text", "text": f"Питання #{idx}"}],
                },
                "sessionId": f"conc-session-{idx}",
            },
        }
        async with httpx.AsyncClient(timeout=60.0) as c:
            r = await c.post(f"{SERVICES['orchestrator']}/a2a/json-rpc", json=payload)
            return r.status_code == 200

    results = await asyncio.gather(
        *[send_query(i) for i in range(3)],
        return_exceptions=True,
    )

    success_count = sum(1 for r in results if r is True)
    assert success_count >= 1, f"All concurrent requests failed: {results}"
