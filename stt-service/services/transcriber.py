"""Whisper transcriber using faster-whisper."""
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import numpy as np

from core.config import settings
from core.exceptions import ModelLoadError, TranscriptionError
from core.logging import get_logger

logger = get_logger(__name__)


class WhisperTranscriber:
    """
    Faster-Whisper transcriber.

    Provides:
    - Lazy model loading
    - Transcription (sync)
    - Word-level timestamps
    - VAD filtering
    - Multi-language support
    """

    # Available Whisper models
    AVAILABLE_MODELS = {
        "tiny", "tiny.en",
        "base", "base.en",
        "small", "small.en",
        "medium", "medium.en",
        "large-v1", "large-v2", "large-v3",
        "distil-large-v3",  # faster distilled version
    }

    # Supported languages
    SUPPORTED_LANGUAGES = {
        "uk", "en", "ru", "de", "fr", "es", "it", "pl",
        "pt", "ja", "zh", "ko", "ar", "hi", "tr", "nl",
        "cs", "sv", "fi", "no", "da", "el", "he", "id",
        "ms", "ro", "sk", "sl", "th", "vi", "bg", "hu",
        # ... and ~80 more
    }

    def __init__(self):
        self.model = None
        self.model_name: Optional[str] = None
        self.device: Optional[str] = None
        self.compute_type: Optional[str] = None
        self._loaded = False

    async def load(self) -> None:
        """Load Whisper model."""
        if self._loaded:
            return

        try:
            from faster_whisper import WhisperModel

            logger.info(
                "loading_whisper_model",
                model=settings.WHISPER_MODEL,
                device=settings.WHISPER_DEVICE,
                compute_type=settings.WHISPER_COMPUTE_TYPE,
            )

            start = time.time()

            self.model = WhisperModel(
                model_size_or_path=settings.WHISPER_MODEL,
                device=settings.WHISPER_DEVICE,
                compute_type=settings.WHISPER_COMPUTE_TYPE,
                cpu_threads=settings.WHISPER_CPU_THREADS or 0,
                num_workers=settings.WHISPER_NUM_WORKERS,
                download_root=settings.MODELS_CACHE_DIR,
            )

            elapsed = time.time() - start
            self.model_name = settings.WHISPER_MODEL
            self.device = settings.WHISPER_DEVICE
            self.compute_type = settings.WHISPER_COMPUTE_TYPE
            self._loaded = True

            logger.info(
                "whisper_model_loaded",
                model=self.model_name,
                elapsed_seconds=round(elapsed, 2),
            )

        except ImportError as e:
            logger.error("faster_whisper_not_installed", error=str(e))
            raise ModelLoadError(
                "faster-whisper is not installed. "
                "Run: pip install faster-whisper"
            )
        except Exception as e:
            logger.error("whisper_model_load_failed", error=str(e))
            raise ModelLoadError(f"Failed to load Whisper model: {str(e)}")

    async def transcribe(
        self,
        audio: Union[np.ndarray, str, Path, bytes],
        language: Optional[str] = None,
        task: str = "transcribe",
        beam_size: Optional[int] = None,
        best_of: Optional[int] = None,
        temperature: Optional[float] = None,
        initial_prompt: Optional[str] = None,
        word_timestamps: bool = True,
        vad_filter: Optional[bool] = None,
        **kwargs,
    ) -> Dict[str, Any]:
        """
        Transcribe audio to text.

        Args:
            audio: numpy array (float32), file path, or bytes
            language: language code (e.g., "uk", "en"), None for auto-detect
            task: "transcribe" or "translate"
            beam_size: beam size for decoding
            best_of: number of candidates
            temperature: sampling temperature (0 = greedy)
            initial_prompt: initial prompt for context
            word_timestamps: include word-level timestamps
            vad_filter: apply voice activity detection
        """
        if not self._loaded:
            await self.load()

        start = time.time()

        try:
            # Use defaults from settings
            beam_size = beam_size if beam_size is not None else settings.WHISPER_BEAM_SIZE
            best_of = best_of if best_of is not None else settings.WHISPER_BEST_OF
            temperature = temperature if temperature is not None else settings.WHISPER_TEMPERATURE
            initial_prompt = initial_prompt or settings.WHISPER_INITIAL_PROMPT
            vad_filter = vad_filter if vad_filter is not None else settings.VAD_FILTER

            # VAD parameters
            vad_parameters = {}
            if vad_filter:
                vad_parameters = {
                    "min_silence_duration_ms": settings.VAD_MIN_SILENCE_DURATION_MS,
                    "speech_pad_ms": settings.VAD_SPEECH_PAD_MS,
                    "threshold": settings.VAD_THRESHOLD,
                }

            # Detect language if needed
            auto_detected = False
            if not language and settings.AUTO_DETECT_LANGUAGE:
                auto_detected = True

            # Transcribe
            segments_iter, info = self.model.transcribe(
                audio=audio,
                language=language,
                task=task,
                beam_size=beam_size,
                best_of=best_of,
                temperature=temperature,
                patience=settings.WHISPER_PATIENCE,
                length_penalty=settings.WHISPER_LENGTH_PENALTY,
                initial_prompt=initial_prompt if initial_prompt else None,
                word_timestamps=word_timestamps,
                vad_filter=vad_filter,
                vad_parameters=vad_parameters if vad_filter else None,
            )

            # Collect segments
            segments = []
            full_text_parts = []
            all_words = []

            for seg in segments_iter:
                seg_dict = {
                    "id": seg.id,
                    "start": seg.start,
                    "end": seg.end,
                    "text": seg.text.strip(),
                    "tokens": seg.tokens,
                    "avg_logprob": seg.avg_logprob,
                    "compression_ratio": seg.compression_ratio,
                    "no_speech_prob": seg.no_speech_prob,
                    "temperature": seg.temperature,
                    "words": [],
                }

                if seg.words:
                    for word in seg.words:
                        word_dict = {
                            "word": word.word,
                            "start": word.start,
                            "end": word.end,
                            "probability": word.probability,
                        }
                        seg_dict["words"].append(word_dict)
                        all_words.append(word_dict)

                segments.append(seg_dict)
                full_text_parts.append(seg_dict["text"])

            full_text = " ".join(full_text_parts).strip()
            processing_time = time.time() - start

            result = {
                "text": full_text,
                "language": info.language,
                "language_probability": info.language_probability,
                "duration": info.duration,
                "segments": segments,
                "words": all_words,
                "processing_time": processing_time,
                "auto_detected_language": auto_detected,
            }

            logger.info(
                "transcription_completed",
                duration=round(info.duration, 2),
                processing_time=round(processing_time, 2),
                language=info.language,
                language_probability=round(info.language_probability, 3),
                text_length=len(full_text),
                rtf=round(processing_time / info.duration, 3) if info.duration > 0 else 0,
            )

            return result

        except Exception as e:
            logger.error("transcription_failed", error=str(e))
            raise TranscriptionError(f"Transcription failed: {str(e)}")

    async def transcribe_segments_stream(
        self,
        audio: Union[np.ndarray, str, Path],
        language: Optional[str] = None,
        **kwargs,
    ):
        """Transcribe and yield segments as they're generated."""
        if not self._loaded:
            await self.load()

        beam_size = kwargs.get("beam_size", settings.WHISPER_BEAM_SIZE)
        vad_filter = kwargs.get("vad_filter", settings.VAD_FILTER)

        try:
            segments_iter, info = self.model.transcribe(
                audio=audio,
                language=language,
                beam_size=beam_size,
                word_timestamps=True,
                vad_filter=vad_filter,
            )

            yield {
                "type": "info",
                "language": info.language,
                "language_probability": info.language_probability,
                "duration": info.duration,
            }

            for seg in segments_iter:
                yield {
                    "type": "segment",
                    "id": seg.id,
                    "start": seg.start,
                    "end": seg.end,
                    "text": seg.text,
                }

            yield {"type": "done"}

        except Exception as e:
            yield {"type": "error", "error": str(e)}

    def is_loaded(self) -> bool:
        """Check if model is loaded."""
        return self._loaded

    async def unload(self) -> None:
        """Unload model from memory."""
        if self.model is not None:
            del self.model
            self.model = None
            self._loaded = False

            # Force CUDA cleanup
            try:
                import torch
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
            except ImportError:
                pass

            logger.info("whisper_model_unloaded")


# Global instance
transcriber = WhisperTranscriber()
