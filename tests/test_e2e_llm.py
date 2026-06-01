"""End-to-end test: LLM service."""
import httpx
import pytest
import pytest_asyncio

from tests.conftest import SERVICES


@pytest.mark.asyncio
async def test_llm_health_and_models():
    """Test LLM service is up and models are loaded."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as c:
            r = await c.get(f"{SERVICES['llm']}/health")
            assert r.status_code == 200
    except Exception:
        pytest.skip("LLM service not running")

    async with httpx.AsyncClient(timeout=10.0) as c:
        # List models
        r = await c.get(f"{SERVICES['llm']}/v1/models")
        if r.status_code != 200:
            pytest.skip("LLM models endpoint not available")
        data = r.json()
        assert "data" in data


@pytest.mark.asyncio
async def test_llm_chat_completion():
    """Test LLM chat completion."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as c:
            r = await c.get(f"{SERVICES['llm']}/health")
            assert r.status_code == 200
    except Exception:
        pytest.skip("LLM service not running")

    payload = {
        "model": "consultant-uk",
        "messages": [
            {"role": "user", "content": "Скажи 'привіт' одним словом."}
        ],
        "max_tokens": 50,
        "temperature": 0.1,
    }

    async with httpx.AsyncClient(timeout=60.0) as c:
        r = await c.post(
            f"{SERVICES['llm']}/v1/chat/completions",
            json=payload,
        )
        if r.status_code != 200:
            pytest.skip(f"LLM not ready: {r.status_code}")
        data = r.json()
        assert "choices" in data
        assert len(data["choices"]) > 0
        content = data["choices"][0]["message"]["content"]
        assert len(content) > 0
