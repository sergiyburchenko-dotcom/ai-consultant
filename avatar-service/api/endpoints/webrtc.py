"""WebRTC signaling endpoints."""
import asyncio
import json
import time
from typing import List

from fastapi import APIRouter, Depends, HTTPException, WebSocket, status

from api.dependencies import get_webrtc_streamer, verify_internal_token
from core.config import settings
from core.logging import get_logger
from models.schemas import (
    WebRTCAnswer,
    WebRTCIceCandidate,
    WebRTCOffer,
)
from services.audio2video_pipeline import Audio2VideoPipeline, audio2video_pipeline
from services.video_handler import VideoHandler
from services.webrtc_streamer import WebRTCStreamer, webrtc_streamer

router = APIRouter()
logger = get_logger(__name__)


@router.post("/sessions")
async def create_session(
    avatar_id: str = None,
    token: str = Depends(verify_internal_token),
    streamer: WebRTCStreamer = Depends(get_webrtc_streamer),
):
    """Create a new WebRTC session."""
    return await streamer.create_peer(avatar_id=avatar_id)


@router.post("/sessions/{session_id}/offer", response_model=WebRTCAnswer)
async def handle_offer(
    session_id: str,
    offer: WebRTCOffer,
    streamer: WebRTCStreamer = Depends(get_webrtc_streamer),
):
    """Handle WebRTC offer from client, return SDP answer."""
    try:
        result = await streamer.handle_offer(
            session_id=session_id,
            sdp=offer.sdp,
            sdp_type=offer.type,
        )
        return WebRTCAnswer(sdp=result["sdp"], type=result["type"], session_id=session_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post("/sessions/{session_id}/ice", status_code=status.HTTP_204_NO_CONTENT)
async def add_ice_candidate(
    session_id: str,
    candidate: WebRTCIceCandidate,
    streamer: WebRTCStreamer = Depends(get_webrtc_streamer),
):
    """Add ICE candidate."""
    try:
        await streamer.add_ice_candidate(session_id, candidate.dict())
        return None
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def close_session(
    session_id: str,
    token: str = Depends(verify_internal_token),
    streamer: WebRTCStreamer = Depends(get_webrtc_streamer),
):
    """Close WebRTC session."""
    await streamer.close_peer(session_id)
    return None


@router.get("/sessions")
async def list_sessions(
    token: str = Depends(verify_internal_token),
    streamer: WebRTCStreamer = Depends(get_webrtc_streamer),
):
    """List active WebRTC sessions."""
    return {"sessions": streamer.list_peers()}


@router.get("/sessions/{session_id}/stats")
async def session_stats(
    session_id: str,
    streamer: WebRTCStreamer = Depends(get_webrtc_streamer),
):
    """Get session statistics."""
    return streamer.get_stats(session_id)


@router.websocket("/ws/{session_id}")
async def webrtc_ws(
    websocket: WebSocket,
    session_id: str,
    streamer: WebRTCStreamer = Depends(get_webrtc_streamer),
):
    """
    WebSocket endpoint for combined WebRTC signaling + frame streaming.

    Protocol:
    1. Client sends SDP offer (JSON)
    2. Server responds with SDP answer
    3. Client sends ICE candidates
    4. Client sends audio (binary) → server responds with JPEG frames (binary)
    """
    await websocket.accept()

    try:
        # Wait for offer
        msg = await websocket.receive_json()
        if msg.get("type") != "offer":
            await websocket.send_json({"type": "error", "message": "Expected offer first"})
            return

        # Create peer if not exists
        if session_id not in streamer.peers:
            await streamer.create_peer(avatar_id=msg.get("avatar_id"), session_id=session_id)

        # Handle offer
        result = await streamer.handle_offer(
            session_id=session_id,
            sdp=msg["sdp"],
            sdp_type="offer",
        )
        await websocket.send_json({
            "type": "answer",
            "sdp": result["sdp"],
            "session_id": session_id,
        })

        # Main loop
        audio_buffer = bytearray()
        while True:
            msg = await websocket.receive()

            if msg.get("type") == "websocket.disconnect":
                break

            if "text" in msg:
                data = json.loads(msg["text"])
                if data.get("type") == "ice":
                    await streamer.add_ice_candidate(session_id, data["candidate"])
                elif data.get("type") == "flush":
                    if len(audio_buffer) > 0:
                        await _stream_frames_ws(
                            websocket, session_id, audio_buffer, streamer,
                        )
                        audio_buffer = bytearray()
                elif data.get("type") == "ping":
                    await websocket.send_json({"type": "pong"})

            elif "bytes" in msg:
                audio_buffer.extend(msg["bytes"])

    except Exception as e:
        logger.error("webrtc_ws_error", session_id=session_id, error=str(e))
    finally:
        try:
            await websocket.close()
        except Exception:
            pass


async def _stream_frames_ws(
    websocket: WebSocket,
    session_id: str,
    audio_bytes: bytes,
    streamer: WebRTCStreamer,
):
    """Stream animated frames to WebRTC peer via WebSocket signaling channel."""
    import numpy as np

    audio_int16 = np.frombuffer(audio_bytes, dtype=np.int16)
    audio_float = audio_int16.astype(np.float32) / 32767.0
    sample_rate = 16000

    if len(audio_float) < sample_rate * 0.2:
        return

    peer = streamer.peers.get(session_id)
    if not peer:
        return

    async for chunk in audio2video_pipeline.animate_stream(
        audio=audio_float,
        sample_rate=sample_rate,
        avatar_id=peer.avatar_id,
        fps=25,
        resolution="512x512",
        chunk_size=5,
    ):
        for i, frame in enumerate(chunk["frames"]):
            jpeg = VideoHandler.frame_to_jpeg_bytes(frame, quality=75)
            # Send length prefix + JPEG
            await websocket.send_bytes(
                len(jpeg).to_bytes(4, "big") + jpeg
            )
            await streamer.push_audio(session_id, b"")  # no-op tracking

        if chunk["is_last_chunk"]:
            await websocket.send_json({"type": "frame_done"})
            break
