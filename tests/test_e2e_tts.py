"""End-to-end test: TTS pipeline (text -> audio)."""
import httpx
import pytest

from tests.conftest import SERVICES


@pytest.mark.asyncio
async def test_tts_synthesis_ukrainian():
    """Test Ukrainian TTS synthesis."""
    if not is_service_up(f"{SERVICES['tts']}/health"):
        pytest.skip("TTS service not running")

    async with httpx.AsyncClient(timeout=30.0) as c:
        r = await c.post(
            f"{SERVICES['tts']}/v1/tts",
            json={
                "text": "Привіт, я AI консультант ХНУ.",
                "speaker": "uk_ua_001",
                "format": "wav",
            },
        )
        assert r.status_code == 200
        assert len(r.content) > 1000
        print(f"✓ TTS produced {len(r.content)} bytes of audio")


@pytest.mark.asyncio
async def test_tts_both_voices():
    """Test both Ukrainian voices."""
    if not is_service_up(f"{SERVICES['tts']}/health"):
        pytest.skip("TTS service not running")

    async with httpx.AsyncClient(timeout=30.0) as c:
        for speaker in ["uk_ua_001", "uk_ua_002"]:
            r = await c.post(
                f"{SERVICES['tts']}/v1/tts",
                json={"text": "Тест.", "speaker": speaker, "format": "wav"},
            )
            assert r.status_code == 200, f"Speaker {speaker} failed: {r.text}"
            assert len(r.content) > 500


def is_service_up(url):
    try:
        r = httpx.get(url, timeout=3)
        return r.status_code < 500
    except Exception:
        return False
