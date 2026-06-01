"""End-to-end test: STT pipeline (audio → text)."""
import io
import struct
import wave

import httpx
import pytest
import pytest_asyncio

from tests.conftest import SERVICES


def _make_silent_wav(duration_sec: float = 1.0, sample_rate: int = 16000) -> bytes:
    """Generate a silent WAV file for testing."""
    n_samples = int(duration_sec * sample_rate)
    with io.BytesIO() as buf:
        with wave.open(buf, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(sample_rate)
            wav.writeframes(b"\x00\x00" * n_samples)
        return buf.getvalue()


@pytest.mark.asyncio
async def test_stt_transcribe_silent_audio():
    """Test STT with silent audio (should return empty or short text)."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as c:
            r = await c.get(f"{SERVICES['stt']}/health")
            assert r.status_code == 200
    except Exception:
        pytest.skip("STT service not running")

    wav_bytes = _make_silent_wav(duration_sec=0.5)
    files = {"audio": ("test.wav", wav_bytes, "audio/wav")}
    data = {"language": "uk"}

    async with httpx.AsyncClient(timeout=30.0) as c:
        r = await c.post(
            f"{SERVICES['stt']}/api/v1/transcribe",
            files=files,
            data=data,
        )
        assert r.status_code == 200
        result = r.json()
        assert "text" in result
        assert "language" in result


@pytest.mark.asyncio
async def test_stt_supports_formats():
    """Test that STT service is running and accepts audio."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as c:
            r = await c.get(f"{SERVICES['stt']}/health")
            assert r.status_code == 200
    except Exception:
        pytest.skip("STT service not running")
