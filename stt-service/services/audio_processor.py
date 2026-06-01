"""Audio processing utilities: format conversion, resampling, VAD."""
import io
from typing import Tuple

import numpy as np
from pydub import AudioSegment

from core.config import settings
from core.exceptions import AudioProcessingError
from core.logging import get_logger

logger = get_logger(__name__)


class AudioProcessor:
    """Audio processing utilities."""

    SUPPORTED_FORMATS = {"wav", "mp3", "ogg", "flac", "m4a", "opus", "webm", "mp4"}

    @staticmethod
    def detect_format(audio_data: bytes) -> str:
        """Detect audio format from magic bytes."""
        if audio_data[:4] == b"RIFF":
            return "wav"
        elif audio_data[:3] == b"ID3" or audio_data[:2] == b"\xff\xfb":
            return "mp3"
        elif audio_data[:4] == b"OggS":
            return "ogg"
        elif audio_data[:4] == b"fLaC":
            return "flac"
        elif audio_data[:4] == b"ftyp":
            return "mp4"
        else:
            return "wav"  # default

    @staticmethod
    def load_audio(
        audio_data: bytes,
        target_sample_rate: int = None,
    ) -> Tuple[np.ndarray, int]:
        """
        Load audio from bytes, convert to mono PCM, resample to target rate.

        Returns:
            (audio_array, sample_rate)
        """
        target_sr = target_sample_rate or settings.TARGET_SAMPLE_RATE

        try:
            # Detect format
            audio_format = AudioProcessor.detect_format(audio_data)

            # Load with pydub
            audio = AudioSegment.from_file(
                io.BytesIO(audio_data),
                format=audio_format if audio_format != "wav" else None,
            )

            # Convert to mono
            if audio.channels > 1:
                audio = audio.set_channels(1)

            # Resample
            if audio.frame_rate != target_sr:
                audio = audio.set_frame_rate(target_sr)

            # Convert to numpy float32
            samples = np.array(audio.get_array_of_samples(), dtype=np.float32)
            samples = samples / 32768.0  # normalize int16 to float32 [-1, 1]

            duration = len(samples) / target_sr
            logger.debug(
                "audio_loaded",
                format=audio_format,
                sample_rate=target_sr,
                duration=duration,
                samples=len(samples),
            )

            return samples, target_sr

        except Exception as e:
            logger.error("audio_load_failed", error=str(e))
            raise AudioProcessingError(f"Failed to load audio: {str(e)}")

    @staticmethod
    def to_wav(
        audio_data: np.ndarray,
        sample_rate: int,
    ) -> bytes:
        """Convert numpy array to WAV bytes."""
        try:
            # Convert float32 to int16
            audio_int16 = (audio_data * 32767).astype(np.int16)

            # Create AudioSegment
            audio = AudioSegment(
                audio_int16.tobytes(),
                frame_rate=sample_rate,
                sample_width=2,
                channels=1,
            )

            # Export to WAV
            buffer = io.BytesIO()
            audio.export(buffer, format="wav")
            return buffer.getvalue()

        except Exception as e:
            logger.error("audio_to_wav_failed", error=str(e))
            raise AudioProcessingError(f"Failed to convert to WAV: {str(e)}")

    @staticmethod
    def bytes_to_array(audio_data: bytes) -> Tuple[np.ndarray, int]:
        """Quickly convert raw 16-bit PCM bytes to float32 numpy array."""
        try:
            audio_int16 = np.frombuffer(audio_data, dtype=np.int16)
            audio_float32 = audio_int16.astype(np.float32) / 32768.0
            return audio_float32, 16000  # Assume 16kHz for raw PCM
        except Exception as e:
            raise AudioProcessingError(f"Failed to convert bytes: {str(e)}")

    @staticmethod
    def get_duration(audio_data: np.ndarray, sample_rate: int) -> float:
        """Get audio duration in seconds."""
        return len(audio_data) / sample_rate

    @staticmethod
    def is_valid_duration(duration: float) -> bool:
        """Check if duration is within limits."""
        return 0 < duration <= settings.MAX_AUDIO_DURATION_SECONDS

    @staticmethod
    def is_valid_size(size_bytes: int) -> bool:
        """Check if file size is within limits."""
        max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
        return 0 < size_bytes <= max_bytes

    @staticmethod
    def resample(
        audio_data: np.ndarray,
        orig_sr: int,
        target_sr: int,
    ) -> np.ndarray:
        """Resample audio to target sample rate."""
        if orig_sr == target_sr:
            return audio_data

        try:
            import scipy.signal as signal

            num_samples = int(len(audio_data) * target_sr / orig_sr)
            resampled = signal.resample(audio_data, num_samples)
            return resampled.astype(np.float32)
        except ImportError:
            # Fallback without scipy
            from math import gcd

            g = gcd(orig_sr, target_sr)
            return np.repeat(
                audio_data[::orig_sr // g],
                target_sr // g,
            )[: int(len(audio_data) * target_sr / orig_sr)]
