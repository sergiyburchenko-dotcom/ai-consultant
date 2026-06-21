"""Animation endpoints: REST + WebSocket streaming."""
import asyncio
import base64
import json
import time
import uuid
from typing import AsyncGenerator, List, Optional

import numpy as np
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, WebSocket, status
from fastapi.responses import JSONResponse, StreamingResponse

from api.dependencies import get_pipeline, verify_internal_token
from core.config import settings
from core.exceptions import AnimationError, ValidationError
from core.logging import get_logger
from schemas import AnimationRequest, AnimationResult, AnimationStreamChunk
from services.audio2video_pipeline import Audio2VideoPipeline
from services.video_handler import VideoHandler

router = APIRouter()
logger = get_logger(__name__)


# ==================== REST ENDPOINTS ====================

@router.post("/from-audio", response_model=AnimationResult)
async def animate_from_audio(
    avatar_id: Optional[str] = Form(None),
    fps: int = Form(25),
    resolution: str = Form("512x512"),
    enhance_lipsync: bool = Form(True),
    audio: UploadFile = File(...),
    token: str = Depends(verify_internal_token),
    pipeline: Audio2VideoPipeline = Depends(get_pipeline),
):
    """
    Animate avatar from uploaded audio file.

    Accepts: WAV, MP3, OGG, FLAC, WebM
    Returns: AnimationResult with base64-encoded frames OR video URL.
    """
    if fps not in (15, 24, 25, 30, 50, 60):
        raise HTTPException(400, f"Invalid fps: {fps}. Use one of 15/24/25/30/50/60")

    audio_bytes = await audio.read()
    if len(audio_bytes) > 50 * 1024 * 1024:  # 50MB
        raise HTTPException(413, "Audio file too large (max 50MB)")

    # Decode audio
    audio_array, sample_rate = await _decode_audio_bytes(audio_bytes, audio.filename or "audio.wav")

    # Animate
    try:
        result = await pipeline.animate_from_audio(
            audio=audio_array,
            sample_rate=sample_rate,
            avatar_id=avatar_id,
            fps=fps,
            resolution=resolution,
            enhance_lipsync=enhance_lipsync,
        )
    except AnimationError as e:
        raise HTTPException(500, f"Animation failed: {str(e)}")

    preview_frames = result["frames"][:3]
    preview_b64 = VideoHandler.frames_to_base64_stream(preview_frames, quality=70)

    return AnimationResult(
        job_id=uuid.uuid4().hex,
        avatar_id=result["avatar_id"],
        frame_count=result["frame_count"],
        duration=result["duration"],
        audio_duration=result["audio_duration"],
        fps=result["fps"],
        resolution=result["resolution"],
        processing_time=result["processing_time"],
        rtf=result["rtf"],
        preview_frames_base64=preview_b64,
    )


@router.post("/from-audio-base64", response_model=AnimationResult)
async def animate_from_audio_base64(
    request: AnimationRequest,
    token: str = Depends(verify_internal_token),
    pipeline: Audio2VideoPipeline = Depends(get_pipeline),
):
    """
    Animate from base64-encoded audio (JSON request body).

    Useful for programmatic access from backend without multipart upload.
    """
    try:
        audio_bytes = base64.b64decode(request.audio_base64)
        audio_array, sample_rate = await _decode_audio_bytes(
            audio_bytes, "audio.wav"
        )
    except Exception as e:
        raise HTTPException(400, f"Invalid base64 audio: {str(e)}")

    try:
        result = await pipeline.animate_from_audio(
            audio=audio_array,
            sample_rate=sample_rate,
            avatar_id=request.avatar_id,
            fps=request.fps,
            resolution=request.resolution,
            enhance_lipsync=request.enhance_lipsync,
        )
    except AnimationError as e:
        raise HTTPException(500, f"Animation failed: {str(e)}")

    return AnimationResult(
        job_id=uuid.uuid4().hex,
        avatar_id=result["avatar_id"],
        frame_count=result["frame_count"],
        duration=result["duration"],
        audio_duration=result["audio_duration"],
        fps=result["fps"],
        resolution=result["resolution"],
        processing_time=result["processing_time"],
        rtf=result["rtf"],
        preview_frames_base64=VideoHandler.frames_to_base64_stream(
            result["frames"][:3], quality=70
        ),
    )


@router.post("/from-audio/video")
async def animate_to_video(
    avatar_id: Optional[str] = Form(None),
    fps: int = Form(25),
    resolution: str = Form("512x512"),
    enhance_lipsync: bool = Form(True),
    audio: UploadFile = File(...),
    token: str = Depends(verify_internal_token),
    pipeline: Audio2VideoPipeline = Depends(get_pipeline),
):
    """Animate and return as MP4 video."""
    audio_bytes = await audio.read()
    audio_array, sample_rate = await _decode_audio_bytes(
        audio_bytes, audio.filename or "audio.wav"
    )

    result = await pipeline.animate_from_audio(
        audio=audio_array,
        sample_rate=sample_rate,
        avatar_id=avatar_id,
        fps=fps,
        resolution=resolution,
        enhance_lipsync=enhance_lipsync,
    )

    video_path = await pipeline.frames_to_video(
        frames=result["frames"],
        fps=result["fps"],
        audio=audio_array,
        audio_sample_rate=sample_rate,
    )

    import os
    from fastapi.responses import FileResponse

    return FileResponse(
        path=video_path,
        media_type="video/mp4",
        filename=f"avatar_{int(time.time())}.mp4",
        background=None,
    )


# ==================== STREAMING ENDPOINTS ====================

@router.post("/stream")
async def animate_stream(
    avatar_id: Optional[str] = Form(None),
    fps: int = Form(25),
    resolution: str = Form("512x512"),
    chunk_size: int = Form(5),
    audio: UploadFile = File(...),
    token: str = Depends(verify_internal_token),
    pipeline: Audio2VideoPipeline = Depends(get_pipeline),
):
    """
    Server-Sent Events (SSE) streaming: client gets frame chunks as they render.

    Each event: {"chunk_index": N, "frames": ["base64_jpeg", ...], "is_last": bool}
    """
    audio_bytes = await audio.read()
    audio_array, sample_rate = await _decode_audio_bytes(
        audio_bytes, audio.filename or "audio.wav"
    )

    async def event_generator() -> AsyncGenerator[str, None]:
        async for chunk in pipeline.animate_stream(
            audio=audio_array,
            sample_rate=sample_rate,
            avatar_id=avatar_id,
            fps=fps,
            resolution=resolution,
            chunk_size=chunk_size,
        ):
            payload = {
                "chunk_index": chunk["chunk_index"],
                "chunk_start_frame": chunk["chunk_start_frame"],
                "chunk_end_frame": chunk["chunk_end_frame"],
                "frames_base64": VideoHandler.frames_to_base64_stream(
                    chunk["frames"], quality=70
                ),
                "fps": chunk["fps"],
                "is_last_chunk": chunk["is_last_chunk"],
                "progress": chunk["progress"],
            }
            yield f"data: {json.dumps(payload)}\n\n"

        yield "data: {\"done\": true}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.websocket("/ws")
async def animate_websocket(
    websocket: WebSocket,
    pipeline: Audio2VideoPipeline = Depends(get_pipeline),
):
    """
    WebSocket endpoint for real-time animation.

    Client sends:
      - Binary: audio chunks (raw PCM 16kHz mono int16)
      - JSON: control messages {"type": "config", "avatar_id": "...", "fps": 25}

    Server sends:
      - Binary: JPEG frame chunks
      - JSON: {"type": "frame", "index": N, "timestamp": T}
    """
    # Verify token from query params (WebSocket can't use headers easily)
    token = websocket.query_params.get("token")
    expected = settings.INTERNAL_SERVICE_TOKEN
    if expected and token != expected:
        await websocket.close(code=4001, reason="Unauthorized")
        return

    await websocket.accept()

    try:
        avatar_id = settings.DEFAULT_AVATAR
        fps = 25
        resolution = "512x512"
        audio_buffer = bytearray()
        sample_rate = 16000

        # Wait for first message (config or audio)
        while True:
            msg = await websocket.receive()

            if msg.get("type") == "websocket.disconnect":
                break

            if "text" in msg:
                # Control message
                data = json.loads(msg["text"])
                if data.get("type") == "config":
                    avatar_id = data.get("avatar_id", avatar_id)
                    fps = data.get("fps", fps)
                    resolution = data.get("resolution", resolution)
                    sample_rate = data.get("sample_rate", sample_rate)
                    await websocket.send_json({
                        "type": "config_ack",
                        "avatar_id": avatar_id,
                        "fps": fps,
                        "resolution": resolution,
                        "sample_rate": sample_rate,
                    })
                elif data.get("type") == "flush":
                    flush_sr = data.get("sample_rate", sample_rate)
                    if len(audio_buffer) > 0:
                        await _process_audio_ws(
                            websocket, audio_buffer, flush_sr,
                            avatar_id, fps, resolution, pipeline,
                        )
                        audio_buffer = bytearray()
                elif data.get("type") == "ping":
                    await websocket.send_json({"type": "pong"})

            elif "bytes" in msg:
                # Accumulate audio
                audio_buffer.extend(msg["bytes"])

    except Exception as e:
        logger.error("websocket_error", error=str(e))
        try:
            await websocket.send_json({"type": "error", "message": str(e)})
        except Exception:
            pass
    finally:
        try:
            await websocket.close()
        except Exception:
            pass


async def _process_audio_ws(
    websocket: WebSocket,
    audio_bytes: bytes,
    sample_rate: int,
    avatar_id: str,
    fps: int,
    resolution: str,
    pipeline: Audio2VideoPipeline,
):
    """Process accumulated audio and stream frames via WebSocket + mediasoup."""
    from api.endpoints.mediasoup import push_frame_to_mediasoup, _broadcasters

    # Convert PCM int16 → float32
    audio_int16 = np.frombuffer(audio_bytes, dtype=np.int16)
    audio_float = audio_int16.astype(np.float32) / 32767.0

    if len(audio_float) < sample_rate * 0.2:  # < 200ms
        return  # Too short

    async for chunk in pipeline.animate_stream(
        audio=audio_float,
        sample_rate=sample_rate,
        avatar_id=avatar_id,
        fps=fps,
        resolution=resolution,
        chunk_size=5,
    ):
        frames_b64 = VideoHandler.frames_to_base64_stream(chunk["frames"], quality=70)

        # Push frames to mediasoup for WebRTC consumers
        for frame_idx, frame in enumerate(chunk["frames"]):
            for session_id, broadcaster in list(_broadcasters.items()):
                try:
                    if broadcaster.is_connected and broadcaster.ffmpeg_process:
                        # Resize frame to match FFmpeg input size
                        target_w = getattr(broadcaster, '_target_width', 256)
                        target_h = getattr(broadcaster, '_target_height', 256)
                        h, w = frame.shape[:2]
                        if w != target_w or h != target_h:
                            from PIL import Image as PILImage
                            img = PILImage.fromarray(frame)
                            img = img.resize((target_w, target_h), PILImage.Resampling.LANCZOS)
                            frame_resized = np.array(img)
                        else:
                            frame_resized = frame
                        await push_frame_to_mediasoup(session_id, frame_resized)
                except Exception as e:
                    logger.debug(f"Mediasoup push frame error for {session_id}: {e}")

        # Send frames via WebSocket
        for i, b64 in enumerate(frames_b64):
            await websocket.send_json({
                "type": "frame",
                "chunk_index": chunk["chunk_index"],
                "frame_index": chunk["chunk_start_frame"] + i,
                "timestamp": (chunk["chunk_start_frame"] + i) / fps,
                "jpeg_base64": b64,
            })

    await websocket.send_json({"type": "done"})


# ==================== HELPERS ====================

async def _decode_audio_bytes(audio_bytes: bytes, filename: str) -> tuple:
    """Decode audio file bytes to (np.ndarray, sample_rate)."""
    try:
        import io
        import soundfile as sf

        audio, sr = sf.read(io.BytesIO(audio_bytes), dtype="float32")
        # Convert to mono
        if len(audio.shape) > 1:
            audio = audio.mean(axis=1)
        return audio, sr
    except ImportError:
        try:
            from pydub import AudioSegment
            import io

            seg = AudioSegment.from_file(io.BytesIO(audio_bytes))
            seg = seg.set_channels(1).set_frame_rate(16000)
            audio = np.array(seg.get_array_of_samples(), dtype=np.float32) / 32767.0
            return audio, 16000
        except Exception as e:
            raise HTTPException(400, f"Cannot decode audio: {str(e)}")
    except Exception as e:
        raise HTTPException(400, f"Cannot decode audio: {str(e)}")
