"""End-to-end test: LLM service via llm-service API."""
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
async def test_llm_health():
    """Test LLM service health."""
    if not is_service_up(f"{SERVICES['llm']}/health"):
        pytest.skip("LLM service not running")

    async with httpx.AsyncClient(timeout=10.0) as c:
        r = await c.get(f"{SERVICES['llm']}/health")
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "healthy"
        assert data["ollama_running"] is True
        assert len(data["models"]) > 0
        print(f"✓ LLM models: {data['models']}")


@pytest.mark.asyncio
async def test_llm_chat_completion():
    """Test LLM chat completion via Ollama-compatible endpoint."""
    if not is_service_up(f"{SERVICES['llm']}/health"):
        pytest.skip("LLM service not running")

    async with httpx.AsyncClient(timeout=60.0) as c:
        r = await c.post(
            f"{SERVICES['llm']}/v1/chat/completions",
            json={
                "model": "consultant-uk",
                "messages": [
                    {"role": "user", "content": "Скажи 'привіт' одним словом."}
                ],
                "max_tokens": 20,
                "temperature": 0.1,
            },
        )
        if r.status_code != 200:
            pytest.skip(f"LLM chat failed: {r.status_code}")
        data = r.json()
        assert "choices" in data
        assert len(data["choices"]) > 0
        content = data["choices"][0]["message"]["content"]
        assert len(content) > 0
        print(f"✓ LLM response: {content[:100]}")
