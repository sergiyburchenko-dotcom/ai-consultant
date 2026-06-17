"""Audio2Video pipeline: orchestrate STT-free full pipeline from audio to frames."""
import asyncio
import os
import time
from typing import Any, AsyncGenerator, Dict, Optional

import numpy as np

from core.config import settings
from core.exceptions import AnimationError
from core.logging import get_logger
from services.avatar_manager import avatar_manager
from services.liveportrait_wrapper import liveportrait
from services.video_handler import VideoHandler

logger = get_logger(__name__)


class Audio2VideoPipeline:
    """
    Full pipeline: audio waveform (or text + TTS) → animated avatar video frames.

    Steps:
    1. (Optional) If text only: TTS to audio
    2. (Optional) Audio preprocessing (denoise, normalize)
    3. Load source avatar image
    4. Run LivePortrait animation
    5. Stream frames back via async iterator
    """

    def __init__(self):
        self._initialized = False

    async def initialize(self) -> None:
        """Load models."""
        if self._initialized:
            return

        logger.info("pipeline_initializing")
        await liveportrait.load()
        self._initialized = True
        logger.info("pipeline_initialized")

    async def animate_from_audio(
        self,
        audio: np.ndarray,
        sample_rate: int,
        avatar_id: Optional[str] = None,
        fps: int = 25,
        resolution: str = "512x512",
        enhance_lipsync: bool = True,
    ) -> Dict[str, Any]:
        """
        Generate animated frames from audio waveform.

        Args:
            audio: audio waveform (samples,) float32 in [-1, 1]
            sample_rate: audio sample rate (Hz)
            avatar_id: source avatar identifier
            fps: output frames per second
            resolution: "WIDTHxHEIGHT"
            enhance_lipsync: apply additional lip-sync refinement

        Returns:
            {
                "frames": np.ndarray (N, H, W, 3) uint8,
                "fps": int,
                "frame_count": int,
                "duration": float,
                "audio_duration": float,
                "avatar_id": str,
                "processing_time": float,
            }
        """
        if not self._initialized:
            await self.initialize()

        start = time.time()

        # 1. Load source avatar
        source_image = await asyncio.to_thread(
            avatar_manager.load_avatar_image, avatar_id
        )

        # 2. Resample audio if needed
        if sample_rate != 16000:
            audio = await self._resample_audio(audio, sample_rate, 16000)
            sample_rate = 16000

        # 3. Run LivePortrait animation
        result = await liveportrait.animate(
            source_image=source_image,
            driving_audio=audio,
            audio_sample_rate=sample_rate,
            fps=fps,
            resolution=resolution,
            enhance_lipsync=enhance_lipsync,
        )

        total_time = time.time() - start
        audio_duration = len(audio) / sample_rate
        rtf = total_time / max(audio_duration, 0.001)

        logger.info(
            "audio2video_completed",
            avatar_id=avatar_id or settings.DEFAULT_AVATAR,
            frame_count=result["frame_count"],
            audio_duration=round(audio_duration, 2),
            processing_time=round(total_time, 2),
            rtf=round(rtf, 3),
        )

        return {
            "frames": result["frames"],
            "fps": result["fps"],
            "frame_count": result["frame_count"],
            "duration": result["duration"],
            "audio_duration": audio_duration,
            "avatar_id": avatar_id or settings.DEFAULT_AVATAR,
            "resolution": result["resolution"],
            "processing_time": total_time,
            "rtf": rtf,
        }

    async def animate_stream(
        self,
        audio: np.ndarray,
        sample_rate: int,
        avatar_id: Optional[str] = None,
        fps: int = 25,
        resolution: str = "512x512",
        chunk_size: int = 5,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Stream animated frames as they are generated (chunks of N frames).

        Useful for low-latency WebRTC scenarios: clients see the avatar start
        animating within ~1 second rather than waiting for full video render.
        """
        if not self._initialized:
            await self.initialize()

        # Compute expected total frames
        audio_duration = len(audio) / sample_rate
        total_frames = max(1, int(audio_duration * fps))

        # Load avatar
        source_image = await asyncio.to_thread(
            avatar_manager.load_avatar_image, avatar_id
        )

        if sample_rate != 16000:
            audio = await self._resample_audio(audio, sample_rate, 16000)
            sample_rate = 16000

        # Process in chunks
        chunk_start = 0
        chunk_idx = 0

        while chunk_start < total_frames:
            chunk_end = min(chunk_start + chunk_size, total_frames)
            chunk_frames = chunk_end - chunk_start

            # Audio segment for this chunk
            seg_start_sample = int(chunk_start * sample_rate / fps)
            seg_end_sample = int(chunk_end * sample_rate / fps)
            audio_chunk = audio[seg_start_sample:seg_end_sample]

            # Animate chunk
            result = await liveportrait.animate(
                source_image=source_image,
                driving_audio=audio_chunk,
                audio_sample_rate=sample_rate,
                fps=fps,
                resolution=resolution,
                enhance_lipsync=False,
            )

            yield {
                "chunk_index": chunk_idx,
                "chunk_start_frame": chunk_start,
                "chunk_end_frame": chunk_end,
                "frames": result["frames"],
                "fps": fps,
                "is_last_chunk": chunk_end >= total_frames,
                "progress": chunk_end / total_frames,
            }

            chunk_start = chunk_end
            chunk_idx += 1

    async def frames_to_jpeg_chunks(
        self,
        frames: np.ndarray,
        fps: int = 25,
        quality: int = 75,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Convert frames to JPEG bytes for streaming."""
        for i, frame in enumerate(frames):
            jpeg_bytes = await asyncio.to_thread(
                VideoHandler.frame_to_jpeg_bytes, frame, quality
            )
            yield {
                "frame_index": i,
                "timestamp": i / fps,
                "jpeg_bytes": jpeg_bytes,
                "is_last": i == len(frames) - 1,
            }

    async def frames_to_video(
        self,
        frames: np.ndarray,
        fps: int,
        output_path: Optional[str] = None,
        audio: Optional[np.ndarray] = None,
        audio_sample_rate: int = 16000,
    ) -> str:
        """Encode frames to MP4 video (optionally with audio)."""
        audio_path = None

        if audio is not None and len(audio) > 0:
            audio_path = await self._save_audio_temp(audio, audio_sample_rate)

        try:
            return await asyncio.to_thread(
                VideoHandler.frames_to_video,
                frames=frames,
                fps=fps,
                output_path=output_path,
                audio_path=audio_path,
            )
        finally:
            if audio_path and os.path.exists(audio_path):
                try:
                    os.unlink(audio_path)
                except OSError:
                    pass

    @staticmethod
    async def _resample_audio(
        audio: np.ndarray,
        orig_sr: int,
        target_sr: int,
    ) -> np.ndarray:
        """Resample audio to target sample rate."""
        if orig_sr == target_sr:
            return audio

        try:
            import scipy.signal
            n_samples = int(len(audio) * target_sr / orig_sr)
            resampled = scipy.signal.resample(audio, n_samples)
            return resampled.astype(np.float32)
        except ImportError:
            ratio = target_sr / orig_sr
            new_len = int(len(audio) * ratio)
            indices = np.arange(new_len) / ratio
            indices = np.clip(indices, 0, len(audio) - 1).astype(int)
            return audio[indices].astype(np.float32)

    @staticmethod
    async def _save_audio_temp(
        audio: np.ndarray,
        sample_rate: int,
    ) -> str:
        """Save audio to temporary WAV file."""
        import tempfile
        import wave

        with tempfile.NamedTemporaryFile(
            suffix=".wav", delete=False, dir=settings.TEMP_DIR
        ) as f:
            audio_int16 = (audio * 32767).astype(np.int16)
            with wave.open(f.name, "wb") as wav_file:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)
                wav_file.setframerate(sample_rate)
                wav_file.writeframes(audio_int16.tobytes())
            return f.name

    def is_initialized(self) -> bool:
        return self._initialized

    async def shutdown(self) -> None:
        """Cleanup resources."""
        await liveportrait.unload()
        avatar_manager.clear_cache()
        self._initialized = False
        logger.info("pipeline_shutdown")


# Global instance
audio2video_pipeline = Audio2VideoPipeline()
