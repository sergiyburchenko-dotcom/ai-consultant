"""Avatar Service client (LivePortrait)."""
from typing import Any, Dict, Optional

from core.config import settings
from core.exceptions import AgentError
from core.logging import get_logger
from services.base_client import BaseHTTPClient

logger = get_logger(__name__)


class AvatarClient(BaseHTTPClient):
    """Client for Avatar Service (LivePortrait)."""

    def __init__(self):
        super().__init__(
            base_url=settings.AVATAR_SERVICE_URL,
            timeout=float(settings.AVATAR_TIMEOUT_SECONDS),
        )

    async def animate(
        self,
        audio_data: bytes,
        avatar_image: Optional[str] = None,
        fps: int = 25,
        quality: str = "high",
    ) -> bytes:
        """Generate animated avatar video from audio."""
        try:
            files = {"audio": ("audio.wav", audio_data, "audio/wav")}
            data = {
                "avatar_image": avatar_image or settings.AVATAR_DEFAULT_IMAGE,
                "fps": fps,
                "quality": quality,
                "format": "mp4",
            }

            response = await self.post(
                "/v1/animate",
                files=files,
                data=data,
            )
            response.raise_for_status()
            return response.content
        except Exception as e:
            logger.error("avatar_animate_failed", error=str(e))
            raise AgentError(f"Avatar animation failed: {str(e)}")

    async def animate_from_url(
        self,
        audio_url: str,
        avatar_image: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Animate from audio URL."""
        try:
            response = await self.post(
                "/v1/animate_url",
                json={
                    "audio_url": audio_url,
                    "avatar_image": avatar_image or settings.AVATAR_DEFAULT_IMAGE,
                },
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error("avatar_animate_url_failed", error=str(e))
            raise AgentError(f"Avatar URL animation failed: {str(e)}")

    async def list_avatars(self) -> list:
        """List available avatar images."""
        try:
            response = await self.get("/v1/avatars")
            response.raise_for_status()
            return response.json().get("avatars", [])
        except Exception as e:
            logger.error("avatar_list_failed", error=str(e))
            return []


# Global client instance
avatar_client = AvatarClient()
