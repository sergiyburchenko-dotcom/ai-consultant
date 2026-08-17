"""STT endpoints: transcription REST + WebSocket."""
import asyncio
import io
import json
import time
import uuid
from typing import Optional

import numpy as np
from fastapi import (
    APIRouter,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.responses import JSONResponse, PlainTextResponse

from core.config import settings
from core.exceptions import AudioProcessingError, TranscriptionError
from core.logging import get_logger
from schemas import TranscriptionResult, TranscriptionSegment, TranscriptionWord
from services import AudioProcessor, transcriber

router = APIRouter()
logger = get_logger(__name__)


@router.get("/health", response_model=dict)
async def health():
    """Detailed health check."""
    cuda_available = settings.WHISPER_DEVICE == "cuda"
    cuda_device_name = None
    cuda_device_count = 0
    if cuda_available:
        try:
            import ctranslate2
            compute_types = ctranslate2.get_supported_compute_types("cuda")
            cuda_available = len(compute_types) > 0
            cuda_device_count = 1 if cuda_available else 0
            cuda_device_name = "NVIDIA GPU (ctranslate2)" if cuda_available else None
        except Exception:
            cuda_available = False

    return {
        "status": "healthy" if transcriber.is_loaded() else "model_not_loaded",
        "version": settings.VERSION,
        "model_loaded": transcriber.is_loaded(),
        "model_name": settings.WHISPER_MODEL,
        "device": settings.WHISPER_DEVICE,
        "compute_type": settings.WHISPER_COMPUTE_TYPE,
        "cuda_available": cuda_available,
        "cuda_device_count": cuda_device_count,
        "cuda_device_name": cuda_device_name,
        "supported_languages": sorted(list(transcriber.SUPPORTED_LANGUAGES))[:20],
        "environment": settings.ENVIRONMENT,
    }


@router.get("/health/ready")
async def ready():
    """Readiness probe."""
    if not transcriber.is_loaded():
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "reason": "model not loaded"},
        )
    return {"status": "ready"}


@router.post("/v1/transcribe", response_model=TranscriptionResult)
async def transcribe_file(
    audio_file: UploadFile = File(..., description="Audio file"),
    language: Optional[str] = Form(None, description="Language code (e.g., 'uk')"),
    task: str = Form("transcribe", description="'transcribe' or 'translate'"),
    beam_size: Optional[int] = Form(None),
    best_of: Optional[int] = Form(None),
    temperature: Optional[float] = Form(None),
    initial_prompt: Optional[str] = Form(None),
    word_timestamps: bool = Form(True),
    vad_filter: Optional[bool] = Form(None),
    output_format: str = Form("json"),
):
    """
    Transcribe audio file (multipart upload).

    Supported formats: WAV, MP3, OGG, FLAC, M4A, Opus, WebM, MP4
    """
    start = time.time()

    try:
        # Read file
        audio_data = await audio_file.read()
        file_size = len(audio_data)

        if not AudioProcessor.is_valid_size(file_size):
            raise HTTPException(
                status_code=413,
                detail=f"File too large (max {settings.MAX_FILE_SIZE_MB}MB)",
            )

        # Load and convert
        samples, sample_rate = AudioProcessor.load_audio(audio_data)
        duration = AudioProcessor.get_duration(samples, sample_rate)

        if not AudioProcessor.is_valid_duration(duration):
            raise HTTPException(
                status_code=413,
                detail=f"Audio too long (max {settings.MAX_AUDIO_DURATION_SECONDS}s)",
            )

        logger.info(
            "transcription_request",
            file_size_bytes=file_size,
            duration=round(duration, 2),
            language=language or "auto",
            task=task,
        )

        # Transcribe
        result = await transcriber.transcribe(
            audio=samples,
            language=language,
            task=task,
            beam_size=beam_size,
            best_of=best_of,
            temperature=temperature,
            initial_prompt=initial_prompt,
            word_timestamps=word_timestamps,
            vad_filter=vad_filter,
        )

        # Format output
        if output_format == "text":
            return PlainTextResponse(content=result["text"])

        elif output_format == "srt":
            srt = _to_srt(result["segments"])
            return PlainTextResponse(content=srt, media_type="text/plain")

        elif output_format == "vtt":
            vtt = _to_vtt(result["segments"])
            return PlainTextResponse(content=vtt, media_type="text/vtt")

        elif output_format == "tsv":
            tsv = _to_tsv(result["segments"])
            return PlainTextResponse(content=tsv, media_type="text/tab-separated-values")

        # Default JSON
        result["total_time"] = time.time() - start
        return result

    except AudioProcessingError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except TranscriptionError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.error("transcription_endpoint_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/v1/transcribe_url")
async def transcribe_url(
    audio_url: str = Query(..., description="URL to audio file"),
    language: Optional[str] = None,
    task: str = "transcribe",
    word_timestamps: bool = True,
    vad_filter: Optional[bool] = None,
):
    """Transcribe audio from URL."""
    import httpx

    start = time.time()

    try:
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.get(audio_url)
            response.raise_for_status()
            audio_data = response.content

        if not AudioProcessor.is_valid_size(len(audio_data)):
            raise HTTPException(
                status_code=413,
                detail=f"File too large (max {settings.MAX_FILE_SIZE_MB}MB)",
            )

        samples, sample_rate = AudioProcessor.load_audio(audio_data)

        result = await transcriber.transcribe(
            audio=samples,
            language=language,
            task=task,
            word_timestamps=word_timestamps,
            vad_filter=vad_filter,
        )

        result["total_time"] = time.time() - start
        return result

    except httpx.HTTPError as e:
        raise HTTPException(status_code=502, detail=f"Failed to fetch audio: {str(e)}")
    except Exception as e:
        logger.error("transcribe_url_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


# ===========================
# WebSocket endpoint
# ===========================
@router.websocket("/v1/ws")
async def websocket_transcribe(websocket: WebSocket):
    """
    WebSocket streaming transcription.

    Protocol:
    1. Client connects
    2. Client sends: {"type": "config", "language": "uk", ...}
    3. Client sends binary frames with audio data (PCM 16kHz mono 16-bit)
    4. Server sends: {"type": "transcript", "text": "...", "is_final": false}
    5. Client sends: {"type": "close"} to finish
    """
    await websocket.accept()
    session_id = str(uuid.uuid4())
    logger.info("ws_connected", session_id=session_id)

    # State
    audio_buffer = bytearray()
    config = {
        "language": None,
        "word_timestamps": True,
        "vad_filter": True,
    }

    try:
        while True:
            message = await websocket.receive()

            if "text" in message:
                # Control message
                try:
                    data = json.loads(message["text"])
                    msg_type = data.get("type")

                    if msg_type == "config":
                        config.update({
                            k: v for k, v in data.items()
                            if k != "type" and k in {
                                "language", "word_timestamps", "vad_filter",
                                "beam_size", "initial_prompt",
                            }
                        })
                        logger.info("ws_config", session_id=session_id, **config)
                        await websocket.send_json({
                            "type": "ready",
                            "session_id": session_id,
                        })

                    elif msg_type == "transcribe":
                        # Transcribe buffered audio
                        if len(audio_buffer) > 0:
                            try:
                                samples, sr = AudioProcessor.bytes_to_array(bytes(audio_buffer))
                                result = await transcriber.transcribe(
                                    audio=samples,
                                    language=config.get("language"),
                                    word_timestamps=config.get("word_timestamps", True),
                                    vad_filter=config.get("vad_filter", True),
                                )
                                await websocket.send_json({
                                    "type": "transcript",
                                    "text": result["text"],
                                    "language": result["language"],
                                    "segments": result["segments"],
                                    "is_final": True,
                                })
                            except Exception as e:
                                await websocket.send_json({
                                    "type": "error",
                                    "error": str(e),
                                })
                            finally:
                                audio_buffer.clear()

                    elif msg_type == "close":
                        await websocket.send_json({"type": "closed"})
                        break

                    elif msg_type == "ping":
                        await websocket.send_json({"type": "pong"})

                except json.JSONDecodeError:
                    await websocket.send_json({
                        "type": "error",
                        "error": "Invalid JSON",
                    })

            elif "bytes" in message:
                # Audio data
                audio_buffer.extend(message["bytes"])
                max_bytes = settings.WS_MAX_AUDIO_SIZE_MB * 1024 * 1024
                if len(audio_buffer) > max_bytes:
                    await websocket.send_json({
                        "type": "error",
                        "error": f"Audio buffer exceeded {settings.WS_MAX_AUDIO_SIZE_MB}MB limit",
                    })
                    audio_buffer.clear()
                    continue
                chunk_duration = len(audio_buffer) / 32000  # 16kHz * 2 bytes

                # Send partial result if buffer is large enough
                if (
                    settings.WS_ENABLE_PARTIAL_RESULTS
                    and chunk_duration >= settings.WS_CHUNK_DURATION_MS / 1000
                ):
                    try:
                        samples, _ = AudioProcessor.bytes_to_array(bytes(audio_buffer))
                        result = await transcriber.transcribe(
                            audio=samples,
                            language=config.get("language"),
                            word_timestamps=False,
                            vad_filter=False,
                        )
                        await websocket.send_json({
                            "type": "transcript",
                            "text": result["text"],
                            "is_final": False,
                        })
                    except Exception as e:
                        logger.warning("partial_transcription_failed", error=str(e))

    except WebSocketDisconnect:
        logger.info("ws_disconnected", session_id=session_id)
    except Exception as e:
        logger.error("ws_error", session_id=session_id, error=str(e))
        try:
            await websocket.send_json({"type": "error", "error": str(e)})
        except Exception:
            pass
    finally:
        logger.info("ws_closed", session_id=session_id)


# ===========================
# Helpers
# ===========================
def _to_srt(segments) -> str:
    """Convert segments to SRT format."""
    lines = []
    for i, seg in enumerate(segments, 1):
        start = _format_timestamp_srt(seg["start"])
        end = _format_timestamp_srt(seg["end"])
        lines.append(f"{i}\n{start} --> {end}\n{seg['text']}\n")
    return "\n".join(lines)


def _to_vtt(segments) -> str:
    """Convert segments to WebVTT format."""
    lines = ["WEBVTT", ""]
    for i, seg in enumerate(segments, 1):
        start = _format_timestamp_vtt(seg["start"])
        end = _format_timestamp_vtt(seg["end"])
        lines.append(f"{i}\n{start} --> {end}\n{seg['text']}\n")
    return "\n".join(lines)


def _to_tsv(segments) -> str:
    """Convert segments to TSV format."""
    lines = ["start\tend\ttext"]
    for seg in segments:
        lines.append(f"{seg['start']:.3f}\t{seg['end']:.3f}\t{seg['text']}")
    return "\n".join(lines)


def _format_timestamp_srt(seconds: float) -> str:
    """Format seconds to SRT timestamp (HH:MM:SS,mmm)."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    ms = int((seconds % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def _format_timestamp_vtt(seconds: float) -> str:
    """Format seconds to WebVTT timestamp (HH:MM:SS.mmm)."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    ms = int((seconds % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}.{ms:03d}"
