"""End-to-end test: STT pipeline (audio -> text)."""
import io
import wave

import httpx
import pytest

from tests.conftest import SERVICES


def _make_silent_wav(duration_sec: float = 1.0, sample_rate: int = 16000) -> bytes:
    n_samples = int(duration_sec * sample_rate)
    with io.BytesIO() as buf:
        with wave.open(buf, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(sample_rate)
            wav.writeframes(b"\x00\x00" * n_samples)
        return buf.getvalue()


def is_service_up(url):
    try:
        r = httpx.get(url, timeout=3)
        return r.status_code < 500
    except Exception:
        return False


@pytest.mark.asyncio
async def test_stt_transcribe_silent_audio():
    """Test STT with silent audio."""
    if not is_service_up(f"{SERVICES['stt']}/health"):
        pytest.skip("STT service not running")

    wav_bytes = _make_silent_wav(duration_sec=0.5)
    files = {"audio_file": ("test.wav", wav_bytes, "audio/wav")}

    async with httpx.AsyncClient(timeout=30.0) as c:
        r = await c.post(
            f"{SERVICES['stt']}/v1/transcribe",
            files=files,
        )
        # STT may return 200 (empty text) or 500 (no speech detected) for silent audio
        assert r.status_code in (200, 500)
        if r.status_code == 200:
            result = r.json()
            assert "text" in result


@pytest.mark.asyncio
async def test_stt_health():
    """Test STT service health."""
    if not is_service_up(f"{SERVICES['stt']}/health"):
        pytest.skip("STT service not running")

    async with httpx.AsyncClient(timeout=5.0) as c:
        r = await c.get(f"{SERVICES['stt']}/health")
        assert r.status_code == 200
        data = r.json()
        assert data["model_loaded"] is True
        assert data["device"] == "cpu"
