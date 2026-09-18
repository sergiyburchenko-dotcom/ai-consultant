"""STT Service client (Faster-Whisper)."""

from typing import Any

from core.config import settings
from core.exceptions import AgentError
from core.logging import get_logger

from services.base_client import BaseHTTPClient

logger = get_logger(__name__)


class STTClient(BaseHTTPClient):
    """Client for STT Service (Faster-Whisper)."""

    def __init__(self):
        super().__init__(
            base_url=settings.STT_SERVICE_URL,
            timeout=float(settings.STT_TIMEOUT_SECONDS),
        )

    async def transcribe(
        self,
        audio_data: bytes,
        language: str | None = None,
        audio_format: str = "wav",
        task: str = "transcribe",
    ) -> dict[str, Any]:
        """Transcribe audio to text."""
        try:
            files = {"audio_file": (f"audio.{audio_format}", audio_data)}
            data = {
                "language": language or settings.STT_LANGUAGE,
                "task": task,
                "output": "json",
            }

            response = await self.post(
                "/v1/transcribe",
                files=files,
                data=data,
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error("stt_transcribe_failed", error=str(e))
            raise AgentError(f"STT transcription failed: {e!s}") from e

    async def transcribe_url(
        self,
        audio_url: str,
        language: str | None = None,
    ) -> dict[str, Any]:
        """Transcribe audio from URL."""
        try:
            response = await self.post(
                "/v1/transcribe_url",
                json={
                    "url": audio_url,
                    "language": language or settings.STT_LANGUAGE,
                },
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error("stt_transcribe_url_failed", error=str(e))
            raise AgentError(f"STT URL transcription failed: {e!s}") from e


# Global client instance
stt_client = STTClient()
