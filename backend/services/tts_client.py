"""TTS Service client (Silero)."""
from typing import Any, Dict, Optional

from core.config import settings
from core.exceptions import AgentError
from core.logging import get_logger
from services.base_client import BaseHTTPClient

logger = get_logger(__name__)


class TTSClient(BaseHTTPClient):
    """Client for TTS Service (Silero)."""

    def __init__(self):
        super().__init__(
            base_url=settings.TTS_SERVICE_URL,
            timeout=float(settings.TTS_TIMEOUT_SECONDS),
        )

    async def synthesize(
        self,
        text: str,
        speaker: Optional[str] = None,
        speed: Optional[float] = None,
        sample_rate: Optional[int] = None,
        audio_format: str = "wav",
    ) -> bytes:
        """Synthesize text to speech. Returns audio bytes."""
        try:
            response = await self.post(
                "/v1/tts",
                json={
                    "text": text,
                    "speaker": speaker or settings.TTS_DEFAULT_SPEAKER,
                    "speed": speed or settings.TTS_DEFAULT_SPEED,
                    "sample_rate": sample_rate or 48000,
                    "format": audio_format,
                },
            )
            response.raise_for_status()
            return response.content
        except Exception as e:
            logger.error("tts_synthesize_failed", error=str(e))
            raise AgentError(f"TTS synthesis failed: {str(e)}")

    async def synthesize_to_url(
        self,
        text: str,
        speaker: Optional[str] = None,
        speed: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Synthesize and get URL to audio file."""
        try:
            response = await self.post(
                "/v1/tts/url",
                json={
                    "text": text,
                    "speaker": speaker or settings.TTS_DEFAULT_SPEAKER,
                    "speed": speed or settings.TTS_DEFAULT_SPEED,
                },
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error("tts_synthesize_url_failed", error=str(e))
            raise AgentError(f"TTS URL synthesis failed: {str(e)}")

    async def list_speakers(self) -> list:
        """List available TTS speakers."""
        try:
            response = await self.get("/v1/speakers")
            response.raise_for_status()
            return response.json().get("speakers", [])
        except Exception as e:
            logger.error("tts_list_speakers_failed", error=str(e))
            return []


# Global client instance
tts_client = TTSClient()
