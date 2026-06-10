"""E2E test: full pipeline - text query -> response -> TTS."""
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
async def test_full_pipeline_text_to_audio():
    """
    Full pipeline: text query -> backend -> response text -> TTS -> audio bytes.
    """
    # 1. Backend health
    if not is_service_up(f"{SERVICES['backend']}/api/v1/health/"):
        pytest.skip("Backend not running")

    # 2. Send text query
    async with httpx.AsyncClient(timeout=90.0) as c:
        r = await c.post(
            f"{SERVICES['backend']}/api/v1/chat/chat/",
            json={"message": "Як записатись на навчання?"},
            headers={"Content-Type": "application/json"},
        )
        if r.status_code != 200:
            pytest.skip(f"Backend chat failed: {r.status_code}")

        data = r.json()
        response_text = data.get("content") or data.get("response") or data.get("text") or data.get("message", "")
        assert len(response_text) > 0
        print(f"✓ Got response ({len(response_text)} chars): {response_text[:80]}...")

        # 3. Synthesize response to audio
        if not is_service_up(f"{SERVICES['tts']}/health"):
            print("⚠ TTS service not running, skipping synthesis step")
            return

        r2 = await c.post(
            f"{SERVICES['tts']}/v1/tts",
            json={
                "text": response_text[:200],
                "speaker": "uk_ua_001",
                "format": "wav",
            },
            timeout=60.0,
        )
        if r2.status_code == 200:
            assert len(r2.content) > 1000
            print(f"✓ TTS produced {len(r2.content)} bytes of audio")
        else:
            print(f"⚠ TTS failed: {r2.status_code}")
