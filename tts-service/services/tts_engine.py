"""Silero TTS engine."""
import hashlib
import time
from typing import Any

import numpy as np
import torch

from core.config import settings
from core.exceptions import (
    ModelLoadError,
    SynthesisError,
)
from core.logging import get_logger

logger = get_logger(__name__)


class SileroTTS:
    """
    Silero TTS wrapper.

    Supports Ukrainian (v4_uk), Russian, English and other languages.
    CPU-friendly, no GPU needed.
    """

    # Speaker metadata
    SPEAKER_METADATA = {
        # Ukrainian v4
        "uk_ua_001": {"language": "uk", "gender": "female", "name": "Оксана"},
        "uk_ua_002": {"language": "uk", "gender": "male", "name": "Богдан"},
        # Russian
        "ru_ru_001": {"language": "ru", "gender": "female", "name": "Алена"},
        "ru_ru_002": {"language": "ru", "gender": "male", "name": "Дмитрий"},
        # English
        "en_en_001": {"language": "en", "gender": "female", "name": "Emma"},
        "en_en_002": {"language": "en", "gender": "male", "name": "John"},
    }

    def __init__(self):
        self.model = None
        self.model_version: str | None = None
        self.device: str | None = None
        self._loaded = False

    async def load(self) -> None:
        """Load Silero TTS model."""
        if self._loaded:
            return

        try:
            logger.info(
                "loading_silero_model",
                version=settings.TTS_MODEL_VERSION,
                device=settings.TTS_DEVICE,
            )

            start = time.time()

            # Set torch threads
            if settings.TTS_NUM_THREADS > 0:
                torch.set_num_threads(settings.TTS_NUM_THREADS)

            # Load model via torch.hub
            # Silero models are loaded from official repo
            # Note: Silero uses "ua" for Ukrainian, not "uk"
            # Speaker names: v4_ua for v4_uk model, v3_ua for v3_uk
            lang = "ua" if "uk" in settings.TTS_MODEL_VERSION else "multilingual"
            speaker = "v4_ua" if "uk" in settings.TTS_MODEL_VERSION else "v3_en"
            self.model, sample_rate = torch.hub.load(
                repo_or_dir="snakers4/silero-models",
                model="silero_tts",
                language=lang,
                speaker=speaker,
                trust_repo=True,
            )

            self.model.to(settings.TTS_DEVICE)
            self.model_version = settings.TTS_MODEL_VERSION
            self.device = settings.TTS_DEVICE
            self._loaded = True

            elapsed = time.time() - start
            logger.info(
                "silero_model_loaded",
                version=self.model_version,
                device=self.device,
                elapsed_seconds=round(elapsed, 2),
            )

        except Exception as e:
            logger.error("silero_model_load_failed", error=str(e))
            raise ModelLoadError(f"Failed to load Silero model: {e!s}") from e

    async def synthesize(
        self,
        text: str,
        speaker: str | None = None,
        speed: float | None = None,
        sample_rate: int | None = None,
        put_accent: bool = True,
        put_yo: bool = True,
    ) -> dict[str, Any]:
        """
        Synthesize text to audio.

        Returns:
            {
                "audio": numpy array (int16),
                "sample_rate": int,
                "duration": float,
                "text_length": int,
                "processing_time": float,
            }
        """
        if not self._loaded:
            await self.load()

        # Strip markdown/formatting: TTS must speak words, not symbols
        # ("зірочка", "дужка"...). Display keeps the original markdown.
        from services.text_clean import clean_text_for_tts
        text = clean_text_for_tts(text)

        # Validate text
        if not text or not text.strip():
            raise SynthesisError("Text is empty (after formatting cleanup)")

        if len(text) > settings.MAX_TEXT_LENGTH:
            raise SynthesisError(
                f"Text too long (max {settings.MAX_TEXT_LENGTH} chars)"
            )

        # Defaults
        speaker = speaker or settings.DEFAULT_SPEAKER

        # Try Piper TTS for Ukrainian female voices (better quality)
        piper_map = {
            "uk_ua_001": "lada",   # Оксана → Piper Lada (female)
        }
        piper_voice = piper_map.get(speaker)
        if piper_voice:
            from services.piper_tts import piper_tts
            result = await piper_tts.synthesize(text, voice=piper_voice, speed=speed or 1.0)
            if result:
                return result
            # Fall through to Silero if Piper fails

        # Map frontend voice names to Silero v4_uk speakers
        speaker_map = {
            "uk_ua_001": "mykyta",    # Оксана (Piper fallback: male Silero)
            "uk_ua_002": "mykyta",    # Богдан (male)
            "ru_ru_001": "baya",      # Алена (female)
            "ru_ru_002": "mykyta",    # Дмитрий (male)
            "en_en_001": "baya",      # Emma (female)
            "en_en_002": "mykyta",    # John (male)
        }
        speaker = speaker_map.get(speaker, speaker)
        valid_speakers = {"mykyta", "random", "baya"}
        if speaker not in valid_speakers:
            speaker = "mykyta"
        speed = speed if speed is not None else settings.DEFAULT_SPEED
        speed = max(settings.MIN_SPEED, min(settings.MAX_SPEED, speed))
        sample_rate = sample_rate or settings.DEFAULT_SAMPLE_RATE

        if sample_rate not in settings.SUPPORTED_SAMPLE_RATES:
            sample_rate = settings.DEFAULT_SAMPLE_RATE

        start = time.time()

        try:
            # Generate audio
            with torch.no_grad():
                audio = self.model.apply_tts(
                    text=text,
                    speaker=speaker,
                    sample_rate=sample_rate,
                    put_accent=put_accent,
                    put_yo=put_yo,
                )

            # Convert to numpy
            if isinstance(audio, torch.Tensor):
                audio_np = audio.cpu().numpy()
            else:
                audio_np = np.array(audio, dtype=np.float32)

            # Convert float32 [-1, 1] to int16
            audio_int16 = (audio_np * 32767).astype(np.int16)
            duration = len(audio_int16) / sample_rate
            processing_time = time.time() - start

            logger.info(
                "synthesis_completed",
                text_length=len(text),
                duration=round(duration, 2),
                processing_time=round(processing_time, 2),
                sample_rate=sample_rate,
                speaker=speaker,
                rtf=round(processing_time / duration, 3) if duration > 0 else 0,
            )

            return {
                "audio": audio_int16,
                "sample_rate": sample_rate,
                "duration": duration,
                "text_length": len(text),
                "processing_time": processing_time,
                "speaker": speaker,
            }

        except Exception as e:
            logger.error("synthesis_failed", error=str(e), text_length=len(text))
            raise SynthesisError(f"Synthesis failed: {e!s}") from e

    async def synthesize_stream(
        self,
        text: str,
        speaker: str | None = None,
        speed: float | None = None,
        sample_rate: int | None = None,
        chunk_size: int = 4096,
    ):
        """
        Stream synthesis (sentence by sentence).
        Yields audio chunks as they're generated.
        """
        if not self._loaded:
            await self.load()

        speaker = speaker or settings.DEFAULT_SPEAKER
        speed = speed if speed is not None else settings.DEFAULT_SPEED
        sample_rate = sample_rate or settings.DEFAULT_SAMPLE_RATE

        # Split text into sentences for streaming
        import re
        sentences = re.split(r'(?<=[.!?])\s+', text)
        sentences = [s.strip() for s in sentences if s.strip()]

        for i, sentence in enumerate(sentences):
            try:
                result = await self.synthesize(
                    text=sentence,
                    speaker=speaker,
                    speed=speed,
                    sample_rate=sample_rate,
                )
                yield {
                    "type": "chunk",
                    "audio": result["audio"],
                    "sample_rate": result["sample_rate"],
                    "duration": result["duration"],
                    "sentence": sentence,
                    "is_last": i == len(sentences) - 1,
                }
            except Exception as e:
                yield {
                    "type": "error",
                    "error": str(e),
                    "sentence": sentence,
                }
                continue

    def list_speakers(self) -> list[str]:
        """List available speakers."""
        return list(self.SPEAKER_METADATA.keys())

    def get_speaker_info(self, speaker_id: str) -> dict | None:
        """Get speaker metadata."""
        return self.SPEAKER_METADATA.get(speaker_id)

    def is_loaded(self) -> bool:
        """Check if model is loaded."""
        return self._loaded

    async def unload(self) -> None:
        """Unload model from memory."""
        if self.model is not None:
            del self.model
            self.model = None
            self._loaded = False

            try:
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
            except Exception:
                pass

            logger.info("silero_model_unloaded")

    @staticmethod
    def hash_text(text: str, speaker: str, speed: float, sample_rate: int = 48000) -> str:
        """Generate cache key for text+speaker+speed+sample_rate."""
        key = f"{text}|{speaker}|{speed}|{sample_rate}"
        return hashlib.md5(key.encode()).hexdigest()


# Global instance
tts_engine = SileroTTS()
