"""WebRTC signaling endpoints."""
import asyncio
import json
import time
from typing import List

from fastapi import APIRouter, Depends, HTTPException, WebSocket, status

from api.dependencies import get_webrtc_streamer, verify_internal_token
from core.config import settings
from core.logging import get_logger
from schemas import (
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
    streamer: WebRTCStreamer = Depends(get_webrtc_streamer),
    token: str = Depends(verify_internal_token),
):
    """Create a new WebRTC session."""
    result = await streamer.create_peer(avatar_id=avatar_id)
    result["ice_servers"] = settings.WEBRTC_ICE_SERVERS
    return result


@router.post("/sessions/{session_id}/offer", response_model=WebRTCAnswer)
async def handle_offer(
    session_id: str,
    offer: WebRTCOffer,
    streamer: WebRTCStreamer = Depends(get_webrtc_streamer),
    token: str = Depends(verify_internal_token),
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


@router.post("/sessions/{session_id}/ice")
async def add_ice_candidate(
    session_id: str,
    candidate: WebRTCIceCandidate,
    streamer: WebRTCStreamer = Depends(get_webrtc_streamer),
    token: str = Depends(verify_internal_token),
):
    """Add ICE candidate. Returns server-side candidates gathered so far."""
    try:
        out_candidates = await streamer.add_ice_candidate(session_id, candidate.dict())
        return {"candidates": out_candidates}
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get("/sessions/{session_id}/ice/candidates")
async def get_ice_candidates(
    session_id: str,
    streamer: WebRTCStreamer = Depends(get_webrtc_streamer),
    token: str = Depends(verify_internal_token),
):
    """Poll for server-side ICE candidates (trickle ICE from aiortc)."""
    if session_id not in streamer.peers:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    peer = streamer.peers[session_id]
    out = list(peer._out_candidates)
    peer._out_candidates.clear()
    return {"candidates": out}


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def close_session(
    session_id: str,
    streamer: WebRTCStreamer = Depends(get_webrtc_streamer),
    token: str = Depends(verify_internal_token),
):
    """Close WebRTC session."""
    await streamer.close_peer(session_id)
    return None


@router.get("/sessions")
async def list_sessions(
    streamer: WebRTCStreamer = Depends(get_webrtc_streamer),
    token: str = Depends(verify_internal_token),
):
    """List active WebRTC sessions."""
    return {"sessions": streamer.list_peers()}


@router.get("/sessions/{session_id}/stats")
async def session_stats(
    session_id: str,
    streamer: WebRTCStreamer = Depends(get_webrtc_streamer),
    token: str = Depends(verify_internal_token),
):
    """Get session statistics."""
    return streamer.get_stats(session_id)


@router.post("/sessions/{session_id}/animate")
async def animate_and_push(
    session_id: str,
    audio_base64: str,
    fps: int = 15,
    resolution: str = "256x256",
    streamer: WebRTCStreamer = Depends(get_webrtc_streamer),
    token: str = Depends(verify_internal_token),
):
    """
    Animate avatar from audio and push frames through WebRTC video track.

    This is the primary endpoint for real-time avatar animation:
    1. Client sends base64 audio
    2. Server generates LivePortrait frames
    3. Frames are pushed through the WebRTC video track
    4. Client receives VP8 video in real-time
    """
    import base64
    import numpy as np

    if session_id not in streamer.peers:
        raise HTTPException(status_code=404, detail="Session not found")

    peer = streamer.peers[session_id]
    if not peer.video_track:
        raise HTTPException(status_code=400, detail="No video track")

    try:
        # Decode audio
        audio_bytes = base64.b64decode(audio_base64)
        audio_int16 = np.frombuffer(audio_bytes, dtype=np.int16)
        audio_float = audio_int16.astype(np.float32) / 32767.0

        if len(audio_float) < 16000 * 0.1:  # < 100ms
            return {"status": "skipped", "reason": "audio too short"}

        # Generate frames and push to WebRTC
        frame_count = 0
        async for chunk in audio2video_pipeline.animate_stream(
            audio=audio_float,
            sample_rate=16000,
            avatar_id=peer.avatar_id,
            fps=fps,
            resolution=resolution,
            chunk_size=5,
        ):
            for frame in chunk["frames"]:
                jpeg_bytes = VideoHandler.frame_to_jpeg_bytes(frame, quality=75)
                await peer.video_track.push_frame(jpeg_bytes)
                peer.frames_pushed += 1
                frame_count += 1

        return {"status": "ok", "frames_pushed": frame_count}

    except Exception as e:
        logger.error("animate_push_failed", session_id=session_id, error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sessions/{session_id}/animate-rest")
async def animate_rest(
    session_id: str,
    audio_base64: str,
    fps: int = 15,
    resolution: str = "256x256",
    streamer: WebRTCStreamer = Depends(get_webrtc_streamer),
    token: str = Depends(verify_internal_token),
):
    """
    Animate and push frames, but return the result as base64 JPEG array.
    Fallback for clients that can't use WebRTC video tracks.
    """
    import base64
    import numpy as np

    if session_id not in streamer.peers:
        raise HTTPException(status_code=404, detail="Session not found")

    peer = streamer.peers[session_id]

    try:
        audio_bytes = base64.b64decode(audio_base64)
        audio_int16 = np.frombuffer(audio_bytes, dtype=np.int16)
        audio_float = audio_int16.astype(np.float32) / 32767.0

        if len(audio_float) < 16000 * 0.1:
            return {"status": "skipped", "frames": []}

        frames_base64 = []
        async for chunk in audio2video_pipeline.animate_stream(
            audio=audio_float,
            sample_rate=16000,
            avatar_id=peer.avatar_id,
            fps=fps,
            resolution=resolution,
            chunk_size=5,
        ):
            for frame in chunk["frames"]:
                jpeg_bytes = VideoHandler.frame_to_jpeg_bytes(frame, quality=75)
                frames_base64.append(base64.b64encode(jpeg_bytes).decode("utf-8"))

        return {"status": "ok", "frames": frames_base64}

    except Exception as e:
        logger.error("animate_rest_failed", session_id=session_id, error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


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

    token = websocket.query_params.get("token", "")
    if settings.INTERNAL_SERVICE_TOKEN and token != settings.INTERNAL_SERVICE_TOKEN:
        await websocket.close(code=4001, reason="Unauthorized")
        return

    MAX_AUDIO_BUFFER = 10 * 1024 * 1024  # 10MB

    try:
        msg = await websocket.receive_json()
        if msg.get("type") != "offer":
            await websocket.send_json({"type": "error", "message": "Expected offer first"})
            return

        if session_id not in streamer.peers:
            await streamer.create_peer(avatar_id=msg.get("avatar_id"), session_id=session_id)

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
                if len(audio_buffer) + len(msg["bytes"]) > MAX_AUDIO_BUFFER:
                    logger.warning("ws_audio_buffer_overflow", session_id=session_id)
                    audio_buffer.clear()
                audio_buffer.extend(msg["bytes"])

    except Exception as e:
        logger.error("webrtc_ws_error", session_id=session_id, error=str(e))
    finally:
        try:
            await streamer.close_peer(session_id)
        except Exception:
            pass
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

            # Also push to WebRTC track if available
            if peer.video_track:
                await peer.video_track.push_frame(jpeg)
                peer.frames_pushed += 1

        if chunk["is_last_chunk"]:
            await websocket.send_json({"type": "frame_done"})
            break
