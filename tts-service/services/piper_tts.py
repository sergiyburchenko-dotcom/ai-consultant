"""Piper TTS engine for high-quality Ukrainian female voice."""
import io
import os
import time
from pathlib import Path
from typing import Any, Dict, Optional

import numpy as np
import soundfile as sf

from core.logging import get_logger

logger = get_logger(__name__)

# Piper voice model paths (relative to /app/models/piper/)
PIPER_MODELS_DIR = Path("/app/models/piper")


class PiperTTS:
    """
    Piper TTS wrapper for ONNX-based neural speech synthesis.
    
    Uses Piper's ONNX models directly via onnxruntime for fast CPU inference.
    Supports Ukrainian female voice (Lada).
    """

    # Voice definitions
    VOICES = {
        "lada": {
            "model": "uk_UA-lada-x_low.onnx",
            "language": "uk",
            "gender": "female",
            "name": "Лада",
            "sample_rate": 16000,
        },
    }

    def __init__(self):
        self._voices: Dict[str, Any] = {}
        self._loaded = False

    async def load(self) -> None:
        """Pre-download Piper voice models if not present."""
        if self._loaded:
            return

        try:
            import subprocess

            models_dir = PIPER_MODELS_DIR
            models_dir.mkdir(parents=True, exist_ok=True)

            voice = self.VOICES["lada"]
            model_path = models_dir / voice["model"]
            config_path = models_dir / (voice["model"] + ".json")

            if not model_path.exists():
                logger.info("downloading_piper_lada_model")
                # Download model from HuggingFace
                model_url = (
                    "https://huggingface.co/rhasspy/piper-voices/"
                    "resolve/v1.0.0/uk/uk_UA/lada/x_low/"
                    "uk_UA-lada-x_low.onnx?download=true"
                )
                config_url = (
                    "https://huggingface.co/rhasspy/piper-voices/"
                    "resolve/v1.0.0/uk/uk_UA/lada/x_low/"
                    "uk_UA-lada-x_low.onnx.json?download=true"
                )
                subprocess.run(
                    ["curl", "-sfL", "-o", str(model_path), model_url],
                    check=True, timeout=60,
                )
                subprocess.run(
                    ["curl", "-sfL", "-o", str(config_path), config_url],
                    check=True, timeout=60,
                )
                logger.info(
                    "piper_model_downloaded",
                    model=str(model_path),
                    size=model_path.stat().st_size,
                )

            self._loaded = True
            logger.info("piper_tts_loaded", voices=list(self.VOICES.keys()))

        except Exception as e:
            logger.error("piper_tts_load_failed", error=str(e))
            # Don't raise — Silero is the primary engine, Piper is optional

    async def synthesize(
        self,
        text: str,
        voice: str = "lada",
        speed: float = 1.0,
    ) -> Optional[Dict[str, Any]]:
        """
        Synthesize text to audio using Piper TTS.

        Returns:
            {
                "audio": numpy array (int16),
                "sample_rate": int,
                "duration": float,
                "text_length": int,
                "processing_time": float,
            }
        or None if Piper is not available.
        """
        if not self._loaded:
            await self.load()

        if not self._loaded or voice not in self.VOICES:
            return None

        try:
            from piper import PiperVoice

            voice_def = self.VOICES[voice]
            model_path = PIPER_MODELS_DIR / voice_def["model"]

            # Cache loaded voice model
            if voice not in self._voices:
                self._voices[voice] = PiperVoice.load(str(model_path))
            piper_voice = self._voices[voice]

            start = time.time()

            # synthesize() returns AudioChunk objects with audio_int16_array
            audio_chunks = []
            for chunk in piper_voice.synthesize(text):
                audio_chunks.append(chunk.audio_int16_array)

            audio_np = np.concatenate(audio_chunks)
            # Get sample_rate from the model config
            sample_rate = getattr(piper_voice.config, "sample_rate", voice_def["sample_rate"])
            duration = len(audio_np) / sample_rate
            processing_time = time.time() - start

            logger.info(
                "piper_synthesis_complete",
                voice=voice,
                text_length=len(text),
                duration=round(duration, 2),
                processing_time=round(processing_time, 3),
            )

            return {
                "audio": audio_np,
                "sample_rate": sample_rate,
                "duration": duration,
                "text_length": len(text),
                "processing_time": processing_time,
                "speaker": "lada",
            }

        except ImportError:
            logger.warning("piper_not_installed")
            return None
        except Exception as e:
            logger.error("piper_synthesis_failed", error=str(e), voice=voice)
            return None

    def is_available(self) -> bool:
        """Check if Piper TTS models are present (even if not yet loaded)."""
        if self._loaded:
            return True
        # Check if model files exist on disk
        model_path = PIPER_MODELS_DIR / self.VOICES["lada"]["model"]
        return model_path.exists()


# Singleton
piper_tts = PiperTTS()
