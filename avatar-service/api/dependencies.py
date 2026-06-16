"""API dependencies for FastDI."""
from typing import Optional

from fastapi import Depends, Header, HTTPException, status

from core.config import settings
from core.logging import get_logger
from services.avatar_manager import avatar_manager
from services.vrm_manager import vrm_manager
from services.audio2video_pipeline import audio2video_pipeline
from services.webrtc_streamer import webrtc_streamer

logger = get_logger(__name__)


async def verify_internal_token(
    x_internal_token: Optional[str] = Header(None, alias="X-Internal-Token"),
) -> str:
    """Verify internal service token (called by backend, not public)."""
    expected = settings.INTERNAL_SERVICE_TOKEN
    if not expected:
        # Token not configured → no auth (dev mode)
        return "anonymous"

    if x_internal_token != expected:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-Internal-Token",
        )
    return x_internal_token


async def get_pipeline():
    """Get the audio2video pipeline (ensure initialized)."""
    if not audio2video_pipeline.is_initialized():
        await audio2video_pipeline.initialize()
    return audio2video_pipeline


async def get_avatar_manager():
    """Get the avatar manager."""
    return avatar_manager


async def get_webrtc_streamer():
    """Get the WebRTC streamer."""
    if not webrtc_streamer._initialized:
        await webrtc_streamer.initialize()
    return webrtc_streamer


async def get_vrm_manager():
    """Get the VRM manager."""
    return vrm_manager
