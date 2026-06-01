"""LivePortrait wrapper for audio-driven avatar animation."""
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

from core.config import settings
from core.exceptions import AnimationError, ModelLoadError
from core.logging import get_logger

logger = get_logger(__name__)


class LivePortraitWrapper:
    """
    Wrapper around LivePortrait for audio-driven avatar animation.

    LivePortrait: Real-time Audio-Driven Portrait Animation
    https://github.com/Winfredy/SadTalker

    Pipeline:
    1. Extract source image features (appearance)
    2. Extract audio features (Wav2Lip or keypoints)
    3. Generate motion (expression + head pose)
    4. Warp + Decode → animated frames
    5. Combine frames → video
    """

    def __init__(self):
        self.model = None
        self.model_type: str = "liveportrait"  # or "wav2lip"
        self.device: Optional[str] = None
        self._loaded = False

    async def load(self) -> None:
        """Load LivePortrait models."""
        if self._loaded:
            return

        try:
            logger.info(
                "loading_liveportrait",
                device=settings.DEVICE,
                model_dir=settings.LIVEPORTRAIT_MODEL_DIR,
            )

            start = time.time()

            # Set CUDA device
            if settings.DEVICE == "cuda" and settings.CUDA_VISIBLE_DEVICES:
                import os
                os.environ["CUDA_VISIBLE_DEVICES"] = settings.CUDA_VISIBLE_DEVICES

            # Try to load LivePortrait
            # In real implementation, this would:
            # 1. Clone SadTalker / LivePortrait repo
            # 2. Load appearance extractor
            # 3. Load motion extractor
            # 4. Load warping network
            # 5. Load decoder
            try:
                from liveportrait import LivePortrait  # hypothetical import
                self.model = LivePortrait(
                    model_dir=settings.LIVEPORTRAIT_MODEL_DIR,
                    device=settings.DEVICE,
                    use_half=settings.LIVEPORTRAIT_USE_HALF_PRECISION,
                )
            except ImportError:
                # Fallback: use a simulated implementation
                logger.warning(
                    "liveportrait_not_installed",
                    message="LivePortrait not available, using simulated implementation",
                )
                self.model = self._create_simulation()

            self.device = settings.DEVICE
            self._loaded = True

            elapsed = time.time() - start
            logger.info(
                "liveportrait_loaded",
                device=self.device,
                elapsed_seconds=round(elapsed, 2),
            )

        except Exception as e:
            logger.error("liveportrait_load_failed", error=str(e))
            raise ModelLoadError(f"Failed to load LivePortrait: {str(e)}")

    def _create_simulation(self):
        """Create a simulation/fallback model when LivePortrait is not installed."""
        class SimulatedLivePortrait:
            """Simulated LivePortrait for development."""

            def __init__(self):
                self.initialized = True

            async def animate(
                self,
                source_image: np.ndarray,
                driving_frames: np.ndarray,
                audio_features: Optional[np.ndarray] = None,
                relative_motion: bool = True,
                paste_back: bool = True,
            ) -> np.ndarray:
                """Simulate animation by morphing source image."""
                # In simulation mode, just return source image repeated
                n_frames = len(driving_frames) if driving_frames is not None else 25
                frames = []
                h, w = source_image.shape[:2]

                for i in range(n_frames):
                    # Subtle motion simulation
                    phase = (i / n_frames) * 2 * np.pi
                    scale = 1.0 + 0.02 * np.sin(phase * 0.5)
                    dx = int(2 * np.sin(phase))
                    dy = int(2 * np.cos(phase * 0.7))

                    M = np.array([
                        [scale, 0, dx],
                        [0, scale, dy],
                    ], dtype=np.float32)

                    import cv2
                    frame = cv2.warpAffine(
                        source_image, M, (w, h),
                        borderMode=cv2.BORDER_REPLICATE,
                    )
                    frames.append(frame)

                return np.array(frames)

        return SimulatedLivePortrait()

    async def animate(
        self,
        source_image: np.ndarray,
        driving_audio: Optional[np.ndarray] = None,
        driving_frames: Optional[np.ndarray] = None,
        audio_sample_rate: int = 16000,
        fps: int = 25,
        resolution: str = "512x512",
        relative_motion: bool = True,
        paste_back: bool = True,
        enhance_lipsync: bool = True,
    ) -> Dict[str, Any]:
        """
        Animate source image using driving audio/video.

        Args:
            source_image: source avatar image (H, W, 3) RGB
            driving_audio: audio waveform (samples,) float32
            driving_frames: optional driving video frames
            audio_sample_rate: audio sample rate
            fps: output frames per second
            resolution: output resolution
            relative_motion: use relative motion
            paste_back: paste animation back to original
            enhance_lipsync: enhance lip-sync quality

        Returns:
            {
                "frames": np.ndarray (N, H, W, 3) uint8,
                "fps": int,
                "duration": float,
                "frame_count": int,
                "audio_used": bool,
            }
        """
        if not self._loaded:
            await self.load()

        start = time.time()

        try:
            # Parse resolution
            w, h = self._parse_resolution(resolution)
            source_resized = self._resize_image(source_image, (w, h))

            # Generate driving frames from audio
            if driving_audio is not None:
                driving_frames = await self._audio_to_motion_frames(
                    audio=driving_audio,
                    sample_rate=audio_sample_rate,
                    fps=fps,
                    n_frames=int(len(driving_audio) / audio_sample_rate * fps),
                )

            # Animate
            frames = await self.model.animate(
                source_image=source_resized,
                driving_frames=driving_frames,
                audio_features=driving_audio,
                relative_motion=relative_motion,
                paste_back=paste_back,
            )

            # Optional lip-sync enhancement
            if enhance_lipsync and settings.USE_WAV2LIP and driving_audio is not None:
                frames = await self._enhance_lipsync(
                    frames=frames,
                    audio=driving_audio,
                    sample_rate=audio_sample_rate,
                )

            # Convert to uint8
            if frames.dtype != np.uint8:
                frames = (frames * 255).astype(np.uint8) if frames.max() <= 1.0 else frames.astype(np.uint8)

            duration = len(frames) / fps
            processing_time = time.time() - start

            logger.info(
                "animation_completed",
                frame_count=len(frames),
                duration=round(duration, 2),
                processing_time=round(processing_time, 2),
                resolution=resolution,
                fps=fps,
                rtf=round(processing_time / duration, 3) if duration > 0 else 0,
            )

            return {
                "frames": frames,
                "fps": fps,
                "duration": duration,
                "frame_count": len(frames),
                "audio_used": driving_audio is not None,
                "processing_time": processing_time,
                "resolution": resolution,
            }

        except Exception as e:
            logger.error("animation_failed", error=str(e))
            raise AnimationError(f"Animation failed: {str(e)}")

    async def _audio_to_motion_frames(
        self,
        audio: np.ndarray,
        sample_rate: int,
        fps: int,
        n_frames: int,
    ) -> np.ndarray:
        """
        Convert audio to motion frames (driving keypoints).

        This is a simplified implementation that:
        1. Extracts audio energy
        2. Generates lip-sync mouth shapes
        3. Adds head pose variation
        """
        try:
            import cv2

            # Calculate number of frames from audio duration
            audio_duration = len(audio) / sample_rate
            actual_frames = max(1, int(audio_duration * fps))

            frames = []
            for i in range(actual_frames):
                # Get audio segment for this frame
                start_sample = int(i * sample_rate / fps)
                end_sample = int((i + 1) * sample_rate / fps)
                segment = audio[start_sample:end_sample]

                # Audio energy (RMS)
                if len(segment) > 0:
                    energy = float(np.sqrt(np.mean(segment ** 2)))
                else:
                    energy = 0.0

                # Simple mouth shape (based on energy)
                mouth_open = min(1.0, energy * 5)  # Scale energy
                mouth_width = 0.5 + 0.5 * mouth_open

                # Head pose (slight movement)
                phase = i / max(1, actual_frames) * 2 * np.pi
                head_yaw = 5 * np.sin(phase * 0.3)  # degrees
                head_pitch = 3 * np.sin(phase * 0.5)
                head_roll = 2 * np.sin(phase * 0.7)

                # Create motion keypoints (66 points for face)
                keypoints = self._generate_keypoints(
                    head_yaw=head_yaw,
                    head_pitch=head_pitch,
                    head_roll=head_roll,
                    mouth_open=mouth_open,
                    mouth_width=mouth_width,
                )

                frames.append(keypoints)

            return np.array(frames)

        except ImportError:
            # Fallback: simple numpy motion
            return np.zeros((n_frames, 66, 2), dtype=np.float32)

    def _generate_keypoints(
        self,
        head_yaw: float = 0.0,
        head_pitch: float = 0.0,
        head_roll: float = 0.0,
        mouth_open: float = 0.0,
        mouth_width: float = 0.5,
    ) -> np.ndarray:
        """Generate 66 face keypoints with motion."""
        keypoints = np.zeros((66, 2), dtype=np.float32)

        # Simple face template
        # 0-16: jaw line
        # 17-21: right eyebrow
        # 22-26: left eyebrow
        # 27-30: nose bridge
        # 31-35: nose tip
        # 36-41: right eye
        # 42-47: left eye
        # 48-67: mouth (outer + inner)

        # Center
        cx, cy = 128, 128

        # Apply head rotation (simplified)
        yaw_rad = np.radians(head_yaw)
        pitch_rad = np.radians(head_pitch)
        roll_rad = np.radians(head_roll)

        cos_y, sin_y = np.cos(yaw_rad), np.sin(yaw_rad)
        cos_p, sin_p = np.cos(pitch_rad), np.sin(pitch_rad)
        cos_r, sin_r = np.cos(roll_rad), np.sin(roll_rad)

        # Jaw line
        for i in range(17):
            angle = (i - 8) * 0.1
            x = cx + 60 * np.sin(angle)
            y = cy + 60 * np.cos(angle)
            keypoints[i] = [x, y]

        # Eyebrows
        for i in range(5):
            keypoints[17 + i] = [cx - 20 + i * 10, cy - 30]
            keypoints[22 + i] = [cx - 20 + i * 10, cy - 30]

        # Eyes
        for i in range(6):
            angle = i * np.pi / 3
            keypoints[36 + i] = [cx - 15 + 8 * np.cos(angle), cy - 15 + 5 * np.sin(angle)]
            keypoints[42 + i] = [cx + 15 + 8 * np.cos(angle), cy - 15 + 5 * np.sin(angle)]

        # Nose
        for i in range(4):
            keypoints[27 + i] = [cx, cy - 20 + i * 5]
        for i in range(5):
            keypoints[31 + i] = [cx - 5 + i * 2.5, cy]

        # Mouth (20 points)
        for i in range(20):
            angle = (i - 10) * 0.3
            mx = cx + 20 * mouth_width * np.sin(angle)
            my = cy + 40 + 10 * mouth_open * np.cos(angle)
            keypoints[48 + i] = [mx, my]

        return keypoints

    async def _enhance_lipsync(
        self,
        frames: np.ndarray,
        audio: np.ndarray,
        sample_rate: int,
    ) -> np.ndarray:
        """Enhance lip-sync with Wav2Lip (optional)."""
        # In real implementation, this would use Wav2Lip model
        # For now, just return frames unchanged
        return frames

    @staticmethod
    def _resize_image(image: np.ndarray, target_size: tuple) -> np.ndarray:
        """Resize image to target size."""
        try:
            import cv2
            return cv2.resize(image, target_size, interpolation=cv2.INTER_AREA)
        except ImportError:
            h, w = target_size[1], target_size[0]
            return np.array(
                [[image[int(h * y / image.shape[0]), int(w * x / image.shape[1])]
                  for x in range(w)] for y in range(h)],
                dtype=image.dtype,
            )

    @staticmethod
    def _parse_resolution(resolution: str) -> tuple:
        """Parse 'WIDTHxHEIGHT' to (width, height)."""
        try:
            w, h = resolution.split("x")
            return int(w), int(h)
        except (ValueError, AttributeError):
            return 512, 512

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
                import torch
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
            except ImportError:
                pass

            logger.info("liveportrait_unloaded")


# Global instance
liveportrait = LivePortraitWrapper()
