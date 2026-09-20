"""TTS endpoints: synthesize REST + streaming."""
import base64
import json
import time
from typing import Literal, Optional

import numpy as np
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel, Field

from core.config import settings
from core.exceptions import (
    AudioProcessingError,
    SpeakerNotFoundError,
    SynthesisError,
    ValidationError,
)
from core.logging import get_logger
from schemas import (
    SpeakerInfo,
    SpeakersResponse,
    SynthesisRequest,
    SynthesisResult,
)
from services import AudioHandler, audio_cache, tts_engine

router = APIRouter()
logger = get_logger(__name__)


# ===========================
# Local schemas for form endpoints
# ===========================
class TextInput(BaseModel):
    """Simple text input."""
    text: str = Field(..., min_length=1, max_length=5000)


# ===========================
# Health
# ===========================
@router.get("/health", response_model=dict)
async def health():
    """Detailed health check."""
    import torch

    cuda_available = torch.cuda.is_available()
    speakers = tts_engine.list_speakers()
    cache_stats = audio_cache.stats()

    return {
        "status": "healthy" if tts_engine.is_loaded() else "model_not_loaded",
        "version": settings.VERSION,
        "model_loaded": tts_engine.is_loaded(),
        "model_version": settings.TTS_MODEL_VERSION,
        "device": settings.TTS_DEVICE,
        "cuda_available": cuda_available,
        "speakers_count": len(speakers),
        "cache_enabled": settings.CACHE_ENABLED,
        "cache": cache_stats,
        "environment": settings.ENVIRONMENT,
    }


@router.get("/v1/speakers", response_model=SpeakersResponse)
async def list_speakers():
    """List all available TTS speakers."""
    speaker_ids = tts_engine.list_speakers()
    speakers = []

    for sid in speaker_ids:
        info = tts_engine.get_speaker_info(sid)
        speakers.append(
            SpeakerInfo(
                id=sid,
                name=info.get("name") if info else None,
                gender=info.get("gender") if info else None,
                language=info.get("language") if info else "uk",
            )
        )

    return SpeakersResponse(
        speakers=speakers,
        total=len(speakers),
        default_speaker=settings.DEFAULT_SPEAKER,
    )


import re
import asyncio
from typing import List

def _split_sentences(text: str) -> List[str]:
    """Split text into sentences for TTS chunking."""
    # Split on sentence boundaries
    sentences = re.split(r'(?<=[.!?;\n])\s+', text.strip())
    sentences = [s.strip() for s in sentences if s.strip()]
    if not sentences:
        return [text]
    # Merge very short sentences (< 10 chars) with previous
    merged = []
    for s in sentences:
        if merged and len(s) < 10:
            merged[-1] = merged[-1] + " " + s
        else:
            merged.append(s)
    return merged if merged else [text]

async def _synthesize_chunked(text: str, speaker, speed, sample_rate, put_accent, put_yo):
    """Synthesize long text by splitting into sentences and concatenating."""
    sentences = _split_sentences(text)
    
    if len(sentences) <= 1 or len(text) <= 300:
        # Short text, synthesize directly
        return await tts_engine.synthesize(
            text=text, speaker=speaker, speed=speed,
            sample_rate=sample_rate, put_accent=put_accent, put_yo=put_yo,
        )
    
    # Synthesize each sentence and concatenate
    all_audio = []
    total_duration = 0.0
    total_time = 0.0
    
    for sentence in sentences:
        try:
            result = await tts_engine.synthesize(
                text=sentence, speaker=speaker, speed=speed,
                sample_rate=sample_rate, put_accent=put_accent, put_yo=put_yo,
            )
            all_audio.append(result["audio"])
            total_duration += result["duration"]
            total_time += result["processing_time"]
        except Exception as e:
            logger.warning("chunk_synthesis_failed", sentence=sentence[:50], error=str(e))
            continue
    
    if not all_audio:
        raise SynthesisError("All chunks failed to synthesize")
    
    # Concatenate
    combined = np.concatenate(all_audio)
    sr = sample_rate or settings.DEFAULT_SAMPLE_RATE
    
    return {
        "audio": combined,
        "sample_rate": sr,
        "duration": total_duration,
        "text_length": len(text),
        "processing_time": total_time,
        "speaker": speaker,
    }

# ===========================
# Synthesize (JSON)
# ===========================
@router.post("/v1/tts", response_model=SynthesisResult)
async def synthesize_json(request: SynthesisRequest):
    """
    Synthesize text to audio (JSON response with base64 or URL).
    """
    try:
        # Check cache
        cache_key = tts_engine.hash_text(
            request.text,
            request.speaker or settings.DEFAULT_SPEAKER,
            request.speed or settings.DEFAULT_SPEED,
        )
        cached = audio_cache.get(cache_key)

        if cached:
            logger.info("tts_cache_hit", text_length=len(request.text))
            return SynthesisResult(
                audio_base64=base64.b64encode(cached).decode("utf-8"),
                duration=len(cached) / 32000,  # approximate
                sample_rate=request.sample_rate or settings.DEFAULT_SAMPLE_RATE,
                text_length=len(request.text),
                processing_time=0.0,
                speaker=request.speaker or settings.DEFAULT_SPEAKER,
                format=request.format,
                model_version=settings.TTS_MODEL_VERSION,
            )

        # Determine format
        fmt = request.format or request.output_format or "wav"

        # Synthesize (with auto-chunking for long text)
        result = await _synthesize_chunked(
            text=request.text,
            speaker=request.speaker,
            speed=request.speed,
            sample_rate=request.sample_rate,
            put_accent=request.put_accent,
            put_yo=request.put_yo,
        )

        # Convert to requested format
        if fmt == "wav":
            audio_data = AudioHandler.numpy_to_wav_bytes(
                result["audio"], result["sample_rate"]
            )
        elif fmt == "mp3":
            audio_data = AudioHandler.numpy_to_mp3_bytes(
                result["audio"], result["sample_rate"]
            )
        elif fmt == "opus":
            audio_data = AudioHandler.numpy_to_opus_bytes(
                result["audio"], result["sample_rate"]
            )
        else:  # pcm
            audio_data = AudioHandler.numpy_to_pcm_bytes(result["audio"])

        # Save to cache
        audio_cache.set(cache_key, audio_data)

        # Save to file (URL)
        audio_url = None
        if settings.SAVE_AUDIO_FILES:
            audio_url = AudioHandler.save_to_file(
                result["audio"],
                result["sample_rate"],
                request.format,
            )

        # Return base64
        return SynthesisResult(
            audio_url=audio_url,
            audio_base64=base64.b64encode(audio_data).decode("utf-8"),
            duration=result["duration"],
            sample_rate=result["sample_rate"],
            text_length=result["text_length"],
            processing_time=result["processing_time"],
            speaker=result["speaker"],
            format=fmt,
            model_version=settings.TTS_MODEL_VERSION,
        )

    except SynthesisError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        logger.error("synthesize_endpoint_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


# ===========================
# Synthesize (binary)
# ===========================
@router.post("/v1/tts/binary")
async def synthesize_binary(
    text: str = Query(..., min_length=1, max_length=5000),
    speaker: Optional[str] = None,
    speed: Optional[float] = Query(None, ge=0.5, le=2.0),
    sample_rate: int = Query(None),
    format: Literal["wav", "mp3", "opus", "pcm"] = "wav",
):
    """
    Synthesize text to audio (direct binary response).
    Best for low-latency use cases (avatar pipeline).
    """
    try:
        result = await _synthesize_chunked(
            text=text,
            speaker=speaker,
            speed=speed,
            sample_rate=sample_rate,
            put_accent=True,
            put_yo=True,
        )

        # Convert
        if format == "wav":
            data = AudioHandler.numpy_to_wav_bytes(result["audio"], result["sample_rate"])
            media_type = "audio/wav"
        elif format == "mp3":
            data = AudioHandler.numpy_to_mp3_bytes(result["audio"], result["sample_rate"])
            media_type = "audio/mpeg"
        elif format == "opus":
            data = AudioHandler.numpy_to_opus_bytes(result["audio"], result["sample_rate"])
            media_type = "audio/opus"
        else:  # pcm
            data = AudioHandler.numpy_to_pcm_bytes(result["audio"])
            media_type = "audio/pcm"

        return Response(
            content=data,
            media_type=media_type,
            headers={
                "X-Audio-Duration": str(result["duration"]),
                "X-Sample-Rate": str(result["sample_rate"]),
                "X-Text-Length": str(result["text_length"]),
                "X-Processing-Time": str(result["processing_time"]),
            },
        )

    except Exception as e:
        logger.error("synthesize_binary_failed", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


# ===========================
# Synthesize (Streaming)
# ===========================
@router.post("/v1/tts/stream")
async def synthesize_stream(
    text: str = Query(..., min_length=1, max_length=5000),
    speaker: Optional[str] = None,
    speed: Optional[float] = Query(None, ge=0.5, le=2.0),
    sample_rate: int = Query(None),
    format: Literal["wav", "mp3", "opus", "pcm"] = "wav",
):
    """
    Stream synthesis sentence-by-sentence as NDJSON.
    """
    async def event_stream():
        try:
            yield json.dumps({
                "type": "start",
                "text_length": len(text),
                "speaker": speaker or settings.DEFAULT_SPEAKER,
            }) + "\n"

            sentence_count = 0
            total_duration = 0.0

            async for chunk in tts_engine.synthesize_stream(
                text=text,
                speaker=speaker,
                speed=speed,
                sample_rate=sample_rate,
            ):
                if chunk["type"] == "chunk":
                    # Convert audio to base64
                    if format == "wav":
                        audio_data = AudioHandler.numpy_to_wav_bytes(
                            chunk["audio"], chunk["sample_rate"]
                        )
                    elif format == "mp3":
                        audio_data = AudioHandler.numpy_to_mp3_bytes(
                            chunk["audio"], chunk["sample_rate"]
                        )
                    elif format == "opus":
                        audio_data = AudioHandler.numpy_to_opus_bytes(
                            chunk["audio"], chunk["sample_rate"]
                        )
                    else:
                        audio_data = AudioHandler.numpy_to_pcm_bytes(chunk["audio"])

                    sentence_count += 1
                    total_duration += chunk["duration"]

                    yield json.dumps({
                        "type": "chunk",
                        "audio": base64.b64encode(audio_data).decode("utf-8"),
                        "sentence": chunk.get("sentence", ""),
                        "duration": chunk["duration"],
                        "sample_rate": chunk["sample_rate"],
                        "is_last": chunk.get("is_last", False),
                    }) + "\n"

                elif chunk["type"] == "error":
                    yield json.dumps({
                        "type": "error",
                        "error": chunk["error"],
                    }) + "\n"

            yield json.dumps({
                "type": "end",
                "total_sentences": sentence_count,
                "total_duration": total_duration,
            }) + "\n"

        except Exception as e:
            yield json.dumps({
                "type": "error",
                "error": str(e),
            }) + "\n"

    return StreamingResponse(
        event_stream(),
        media_type="application/x-ndjson",
    )


# ===========================
# Cache management
# ===========================
@router.get("/v1/cache/stats")
async def cache_stats():
    """Get cache statistics."""
    return audio_cache.stats()


@router.post("/v1/cache/clear")
async def cache_clear():
    """Clear all cached audio."""
    deleted = audio_cache.clear()
    return {"status": "cleared", "deleted_files": deleted}
