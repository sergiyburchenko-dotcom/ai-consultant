"""Audio utilities: format conversion, file saving."""
import base64
import io
import os
import time
import uuid
from pathlib import Path
from typing import Any, Dict, Optional

import numpy as np

from core.config import settings
from core.exceptions import AudioProcessingError
from core.logging import get_logger

logger = get_logger(__name__)


class AudioHandler:
    """Audio format conversion and file handling."""

    @staticmethod
    def numpy_to_wav_bytes(audio: np.ndarray, sample_rate: int) -> bytes:
        """Convert numpy int16 array to WAV bytes."""
        try:
            import scipy.io.wavfile as wavfile

            buffer = io.BytesIO()
            wavfile.write(buffer, sample_rate, audio)
            return buffer.getvalue()
        except ImportError:
            # Fallback: manual WAV header
            return AudioHandler._numpy_to_wav_manual(audio, sample_rate)

    @staticmethod
    def _numpy_to_wav_manual(audio: np.ndarray, sample_rate: int) -> bytes:
        """Manual WAV file generation (no scipy)."""
        import wave

        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)  # 16-bit
            wf.setframerate(sample_rate)
            wf.writeframes(audio.tobytes())
        return buffer.getvalue()

    @staticmethod
    def numpy_to_mp3_bytes(audio: np.ndarray, sample_rate: int) -> bytes:
        """Convert numpy to MP3 bytes (requires pydub + ffmpeg)."""
        try:
            from pydub import AudioSegment

            # Convert int16 to AudioSegment
            audio_segment = AudioSegment(
                audio.tobytes(),
                frame_rate=sample_rate,
                sample_width=2,
                channels=1,
            )

            buffer = io.BytesIO()
            audio_segment.export(buffer, format="mp3", bitrate="128k")
            return buffer.getvalue()
        except Exception as e:
            logger.warning("mp3_conversion_failed", error=str(e))
            # Fallback to WAV
            return AudioHandler.numpy_to_wav_bytes(audio, sample_rate)

    @staticmethod
    def numpy_to_opus_bytes(audio: np.ndarray, sample_rate: int) -> bytes:
        """Convert numpy to Opus bytes (requires pydub + opus codec)."""
        try:
            from pydub import AudioSegment

            audio_segment = AudioSegment(
                audio.tobytes(),
                frame_rate=sample_rate,
                sample_width=2,
                channels=1,
            )

            buffer = io.BytesIO()
            audio_segment.export(buffer, format="opus", bitrate="64k")
            return buffer.getvalue()
        except Exception as e:
            logger.warning("opus_conversion_failed", error=str(e))
            return AudioHandler.numpy_to_wav_bytes(audio, sample_rate)

    @staticmethod
    def numpy_to_pcm_bytes(audio: np.ndarray) -> bytes:
        """Convert to raw PCM (no header)."""
        return audio.tobytes()

    @staticmethod
    def numpy_to_base64(audio: np.ndarray, sample_rate: int, format: str = "wav") -> str:
        """Convert to base64 encoded string."""
        if format == "wav":
            data = AudioHandler.numpy_to_wav_bytes(audio, sample_rate)
        elif format == "mp3":
            data = AudioHandler.numpy_to_mp3_bytes(audio, sample_rate)
        elif format == "opus":
            data = AudioHandler.numpy_to_opus_bytes(audio, sample_rate)
        else:  # pcm
            data = AudioHandler.numpy_to_pcm_bytes(audio)

        return base64.b64encode(data).decode("utf-8")

    @staticmethod
    def save_to_file(
        audio: np.ndarray,
        sample_rate: int,
        format: str = "wav",
        output_dir: Optional[str] = None,
    ) -> str:
        """Save audio to file and return URL/path."""
        output_dir = output_dir or settings.AUDIO_OUTPUT_DIR
        Path(output_dir).mkdir(parents=True, exist_ok=True)

        filename = f"{uuid.uuid4().hex}.{format}"
        filepath = os.path.join(output_dir, filename)

        if format == "wav":
            data = AudioHandler.numpy_to_wav_bytes(audio, sample_rate)
        elif format == "mp3":
            data = AudioHandler.numpy_to_mp3_bytes(audio, sample_rate)
        elif format == "opus":
            data = AudioHandler.numpy_to_opus_bytes(audio, sample_rate)
        else:  # pcm
            data = AudioHandler.numpy_to_pcm_bytes(audio)

        with open(filepath, "wb") as f:
            f.write(data)

        # Generate URL (would be served by nginx in production)
        url = f"/static/audio/{filename}"

        logger.info("audio_saved", filepath=filepath, size=len(data), format=format)
        return url

    @staticmethod
    def change_speed(
        audio: np.ndarray,
        sample_rate: int,
        speed: float,
    ) -> np.ndarray:
        """Change playback speed (1.0 = normal)."""
        if speed == 1.0:
            return audio

        # Simple resampling
        try:
            import scipy.signal as signal

            new_length = int(len(audio) / speed)
            return signal.resample(audio, new_length).astype(np.int16)
        except ImportError:
            return audio
