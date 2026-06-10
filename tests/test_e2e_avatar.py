"""End-to-end test: Avatar pipeline."""
import base64
import io
import json
import wave

import httpx
import pytest

from tests.conftest import SERVICES, INTERNAL_TOKEN


def is_service_up(url):
    try:
        r = httpx.get(url, timeout=3)
        return r.status_code < 500
    except Exception:
        return False


@pytest.mark.asyncio
async def test_avatar_health():
    """Test avatar service health."""
    if not is_service_up(f"{SERVICES['avatar']}/api/v1/health/"):
        pytest.skip("Avatar service not running")

    async with httpx.AsyncClient(timeout=10.0) as c:
        r = await c.get(f"{SERVICES['avatar']}/api/v1/health/")
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "ok"


@pytest.mark.asyncio
async def test_avatar_animate_base64():
    """Test avatar animation with base64 audio."""
    if not is_service_up(f"{SERVICES['avatar']}/api/v1/health/"):
        pytest.skip("Avatar service not running")

    sample_rate = 16000
    duration = 1.0
    n_samples = int(duration * sample_rate)
    with io.BytesIO() as buf:
        with wave.open(buf, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(sample_rate)
            wav.writeframes(b"\x00\x00" * n_samples)
        audio_bytes = buf.getvalue()

    audio_b64 = base64.b64encode(audio_bytes).decode("utf-8")

    async with httpx.AsyncClient(timeout=120.0) as c:
        r = await c.post(
            f"{SERVICES['avatar']}/api/v1/animate/from-audio-base64",
            json={"audio_base64": audio_b64},
            headers={"X-Internal-Token": INTERNAL_TOKEN},
        )
        if r.status_code == 401:
            pytest.skip("Token mismatch")
        assert r.status_code == 200
        result = r.json()
        assert "preview_frames_base64" in result
        assert len(result["preview_frames_base64"]) > 0
        print(f"✓ Generated {len(result['preview_frames_base64'])} frames")
