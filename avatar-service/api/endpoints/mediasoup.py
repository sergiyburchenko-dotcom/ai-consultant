"""
Mediasoup signaling endpoints for avatar-service.

Handles communication with mediasoup-service for setting up
PlainTransport and FFmpeg-based VP8 RTP streaming.
"""

import asyncio
import logging
import time
import uuid

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from services.mediasoup_broadcaster import MediasoupBroadcaster

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/mediasoup", tags=["mediasoup"])

# Active broadcaster sessions
_broadcasters: dict[str, MediasoupBroadcaster] = {}
_session_timestamps: dict[str, float] = {}
_bg_tasks: set[asyncio.Task] = set()


class MediasoupConnectRequest(BaseModel):
    session_id: str | None = None
    room_id: str = "avatar-room"
    width: int = 256
    height: int = 256
    fps: int = 25


class MediasoupConnectResponse(BaseModel):
    session_id: str
    transport_id: str
    producer_id: str
    port: int
    rtcp_port: int | None
    ip: str


class MediasoupPushFrameRequest(BaseModel):
    session_id: str
    jpeg_base64: str  # Base64 encoded JPEG frame


@router.post("/connect", response_model=MediasoupConnectResponse)
async def connect_mediasoup(req: MediasoupConnectRequest):
    """Connect to mediasoup SFU and set up PlainTransport + Producer."""
    # Clean stale sessions first (>30 min old)
    await cleanup_stale_sessions()

    session_id = req.session_id or str(uuid.uuid4())

    if session_id in _broadcasters:
        # Auto-disconnect stale session
        try:
            old = _broadcasters.pop(session_id)
            _dt = asyncio.create_task(old.disconnect())
            _bg_tasks.add(_dt)
            _dt.add_done_callback(_bg_tasks.discard)
            logger.info(f"[Mediasoup] Auto-disconnected stale session: {session_id}")
        except Exception:
            pass

    try:
        broadcaster = MediasoupBroadcaster(session_id, req.room_id)
        info = await broadcaster.connect()

        # Don't start FFmpeg here — it will auto-start on first frame push
        broadcaster._target_width = req.width
        broadcaster._target_height = req.height

        _broadcasters[session_id] = broadcaster
        _session_timestamps[session_id] = time.time()

        return MediasoupConnectResponse(
            session_id=session_id,
            transport_id=info["transport_id"],
            producer_id=info["producer_id"],
            port=info["port"],
            rtcp_port=info.get("rtcp_port"),
            ip=info["ip"],
        )

    except Exception as e:
        logger.error(f"Mediasoup connect failed: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post("/disconnect")
async def disconnect_mediasoup(session_id: str):
    """Disconnect from mediasoup SFU."""
    broadcaster = _broadcasters.pop(session_id, None)
    _session_timestamps.pop(session_id, None)
    if broadcaster:
        await broadcaster.disconnect()
    return {"status": "ok"}


@router.post("/cleanup")
async def cleanup_sessions():
    """Clean up all stale mediasoup sessions."""
    count_before = len(_broadcasters)
    await cleanup_stale_sessions(max_age_seconds=0)
    count_after = len(_broadcasters)
    return {"cleaned": count_before - count_after, "remaining": count_after}


@router.post("/start-stream")
async def start_stream(session_id: str):
    """Start streaming video to mediasoup (reconnect FFmpeg if needed)."""
    broadcaster = _broadcasters.get(session_id)
    if not broadcaster:
        raise HTTPException(status_code=404, detail="Session not found")

    if not broadcaster.is_connected:
        broadcaster.start_ffmpeg()

    return {"status": "ok", "connected": broadcaster.is_connected}


@router.post("/stop-stream")
async def stop_stream(session_id: str):
    """Stop streaming video to mediasoup."""
    broadcaster = _broadcasters.get(session_id)
    if broadcaster:
        broadcaster.stop_ffmpeg()
    return {"status": "ok"}


@router.get("/status")
async def get_status(session_id: str | None = None):
    """Get mediasoup connection status."""
    if session_id:
        broadcaster = _broadcasters.get(session_id)
        if not broadcaster:
            raise HTTPException(status_code=404, detail="Session not found")
        return {
            "session_id": session_id,
            "connected": broadcaster.is_connected,
            "transport_id": broadcaster.video_transport_id,
            "producer_id": broadcaster.video_producer_id,
        }

    return {
        "active_sessions": len(_broadcasters),
        "sessions": list(_broadcasters.keys()),
    }


async def push_frame_to_mediasoup(session_id: str, frame):
    """Push a video frame to mediasoup via FFmpeg.

    Args:
        session_id: Active mediasoup session ID
        frame: numpy array (height, width, 3) RGB uint8
    """
    broadcaster = _broadcasters.get(session_id)
    if not broadcaster or not broadcaster.is_connected:
        return False

    _session_timestamps[session_id] = time.time()
    await broadcaster.push_frame_async(frame)
    return True


async def disconnect_all():
    """Disconnect all active sessions (called on shutdown)."""
    for session_id, broadcaster in _broadcasters.items():
        try:
            await broadcaster.disconnect()
        except Exception as e:
            logger.error(f"Error disconnecting {session_id}: {e}")
    _broadcasters.clear()
    _session_timestamps.clear()


async def cleanup_stale_sessions(max_age_seconds: int = 1800):
    """Disconnect sessions older than max_age_seconds (default 30 min)."""
    now = time.time()
    stale = [sid for sid, ts in _session_timestamps.items() if now - ts > max_age_seconds]
    for sid in stale:
        broadcaster = _broadcasters.pop(sid, None)
        _session_timestamps.pop(sid, None)
        if broadcaster:
            try:
                await broadcaster.disconnect()
                logger.info(f"[Mediasoup] Cleaned up stale session: {sid}")
            except Exception as e:
                logger.error(f"[Mediasoup] Cleanup error for {sid}: {e}")
