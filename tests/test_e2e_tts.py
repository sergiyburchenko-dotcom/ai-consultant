"""End-to-end test: TTS pipeline (text → audio)."""
import io

import httpx
import pytest
import pytest_asyncio

from tests.conftest import SERVICES


@pytest.mark.asyncio
async def test_tts_synthesis_ukrainian():
    """Test Ukrainian TTS synthesis."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as c:
            r = await c.get(f"{SERVICES['tts']}/health")
            assert r.status_code == 200
    except Exception:
        pytest.skip("TTS service not running")

    payload = {
        "text": "Привіт, я AI консультант.",
        "speaker": "uk_ua_001",
        "speed": 1.0,
        "format": "mp3",
    }

    async with httpx.AsyncClient(timeout=30.0) as c:
        r = await c.post(
            f"{SERVICES['tts']}/api/v1/synthesize",
            json=payload,
        )
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("audio/")
        assert len(r.content) > 1000  # Should have some audio data


@pytest.mark.asyncio
async def test_tts_both_voices():
    """Test both Ukrainian voices."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as c:
            r = await c.get(f"{SERVICES['tts']}/health")
            assert r.status_code == 200
    except Exception:
        pytest.skip("TTS service not running")

    for speaker in ["uk_ua_001", "uk_ua_002"]:
        async with httpx.AsyncClient(timeout=30.0) as c:
            r = await c.post(
                f"{SERVICES['tts']}/api/v1/synthesize",
                json={"text": "Тест.", "speaker": speaker, "format": "mp3"},
            )
            assert r.status_code == 200, f"Speaker {speaker} failed"
            assert len(r.content) > 500
