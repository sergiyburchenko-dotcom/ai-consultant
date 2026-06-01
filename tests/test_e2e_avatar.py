"""End-to-end test: Avatar pipeline."""
import asyncio
import io
import wave

import httpx
import pytest
import pytest_asyncio

from tests.conftest import SERVICES


@pytest.mark.asyncio
async def test_avatar_list():
    """Test listing avatars."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as c:
            r = await c.get(f"{SERVICES['avatar']}/api/v1/health/")
            assert r.status_code == 200
    except Exception:
        pytest.skip("Avatar service not running")

    async with httpx.AsyncClient(timeout=10.0) as c:
        r = await c.get(f"{SERVICES['avatar']}/api/v1/avatars/")
        assert r.status_code == 200
        data = r.json()
        assert "avatars" in data
        assert "total" in data


@pytest.mark.asyncio
async def test_avatar_animate_short_audio():
    """Test avatar animation with short audio (3 seconds)."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as c:
            r = await c.get(f"{SERVICES['avatar']}/api/v1/health/")
            assert r.status_code == 200
    except Exception:
        pytest.skip("Avatar service not running")

    # Generate 1 second of silent audio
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

    files = {"audio": ("test.wav", audio_bytes, "audio/wav")}
    data = {"fps": "10", "resolution": "256x256"}

    async with httpx.AsyncClient(timeout=120.0) as c:
        r = await c.post(
            f"{SERVICES['avatar']}/api/v1/animate/from-audio",
            files=files,
            data=data,
            headers={"X-Internal-Token": "test"},
        )
        if r.status_code == 401:
            pytest.skip("Token mismatch — check INTERNAL_SERVICE_TOKEN")
        assert r.status_code == 200
        result = r.json()
        assert "frame_count" in result
        assert result["frame_count"] > 0
        print(f"✓ Generated {result['frame_count']} frames in {result['processing_time']:.2f}s")


@pytest.mark.asyncio
async def test_avatar_webrtc_session():
    """Test WebRTC session creation."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as c:
            r = await c.get(f"{SERVICES['avatar']}/api/v1/health/")
            assert r.status_code == 200
    except Exception:
        pytest.skip("Avatar service not running")

    async with httpx.AsyncClient(timeout=10.0) as c:
        r = await c.post(
            f"{SERVICES['avatar']}/api/v1/webrtc/sessions",
            headers={"X-Internal-Token": "test"},
        )
        if r.status_code == 401:
            pytest.skip("Token mismatch")

        assert r.status_code == 200
        data = r.json()
        assert "session_id" in data
        assert "ice_servers" in data

        # Cleanup
        sid = data["session_id"]
        await c.delete(
            f"{SERVICES['avatar']}/api/v1/webrtc/sessions/{sid}",
            headers={"X-Internal-Token": "test"},
        )
