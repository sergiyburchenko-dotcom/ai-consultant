"""Video utilities: frame-to-video, format conversion."""
import io
import os
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

from core.config import settings
from core.logging import get_logger

logger = get_logger(__name__)


class VideoHandler:
    """Video frame processing utilities."""

    @staticmethod
    def frames_to_video(
        frames: np.ndarray,
        fps: int,
        output_path: Optional[str] = None,
        audio_path: Optional[str] = None,
        codec: str = "libx264",
        bitrate: str = "2M",
        preset: str = "medium",
    ) -> str:
        """
        Convert numpy frames to video file using ffmpeg.

        Args:
            frames: numpy array (N, H, W, 3) uint8 RGB
            fps: frames per second
            output_path: output file path
            audio_path: optional audio to add
            codec: video codec
            bitrate: video bitrate
            preset: encoding preset

        Returns:
            Output file path
        """
        if output_path is None:
            output_path = str(
                Path(settings.OUTPUT_DIR) / f"{uuid.uuid4().hex}.mp4"
            )
            Path(settings.OUTPUT_DIR).mkdir(parents=True, exist_ok=True)

        try:
            import imageio
            import imageio_ffmpeg

            # Use imageio with ffmpeg
            writer = imageio_ffmpeg.write_frames(
                output_path,
                (frames.shape[2], frames.shape[1]),  # (W, H)
                fps=fps,
                codec=codec,
                bitrate=bitrate,
            )
            writer.send(None)  # init

            for frame in frames:
                # imageio expects RGB
                writer.send(frame)

            writer.close()

        except ImportError:
            # Fallback: use OpenCV
            try:
                import cv2

                h, w = frames.shape[1], frames.shape[2]
                fourcc = cv2.VideoWriter_fourcc(*"mp4v")
                writer = cv2.VideoWriter(output_path, fourcc, fps, (w, h))

                for frame in frames:
                    # OpenCV expects BGR
                    frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
                    writer.write(frame_bgr)

                writer.release()

            except ImportError:
                raise ImportError(
                    "Need imageio_ffmpeg or opencv-python for video encoding"
                )

        # Add audio if provided
        if audio_path and os.path.exists(audio_path):
            VideoHandler._add_audio_to_video(
                video_path=output_path,
                audio_path=audio_path,
            )

        file_size = os.path.getsize(output_path)
        logger.info(
            "video_saved",
            path=output_path,
            frames=len(frames),
            fps=fps,
            size=file_size,
        )

        return output_path

    @staticmethod
    def _add_audio_to_video(video_path: str, audio_path: str) -> None:
        """Add audio track to video using ffmpeg."""
        try:
            import subprocess

            temp_path = video_path + ".tmp.mp4"

            cmd = [
                "ffmpeg", "-y",
                "-i", video_path,
                "-i", audio_path,
                "-c:v", "copy",
                "-c:a", "aac",
                "-b:a", "128k",
                "-shortest",
                temp_path,
            ]

            subprocess.run(cmd, check=True, capture_output=True)

            os.replace(temp_path, video_path)
            logger.info("audio_added_to_video", path=video_path)

        except Exception as e:
            logger.warning("audio_add_failed", error=str(e))

    @staticmethod
    def frame_to_jpeg_bytes(frame: np.ndarray, quality: int = 85) -> bytes:
        """Convert single frame to JPEG bytes."""
        try:
            import cv2
            encode_params = [cv2.IMWRITE_JPEG_QUALITY, quality]
            frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            success, buffer = cv2.imencode(".jpg", frame_bgr, encode_params)
            if not success:
                raise RuntimeError("Failed to encode JPEG")
            return buffer.tobytes()
        except ImportError:
            # Fallback: PIL
            from PIL import Image
            img = Image.fromarray(frame)
            buffer = io.BytesIO()
            img.save(buffer, format="JPEG", quality=quality)
            return buffer.getvalue()

    @staticmethod
    def frames_to_base64_stream(
        frames: np.ndarray,
        quality: int = 75,
    ) -> List[str]:
        """Convert frames to base64 JPEG strings."""
        import base64

        result = []
        for frame in frames:
            jpeg_bytes = VideoHandler.frame_to_jpeg_bytes(frame, quality)
            result.append(base64.b64encode(jpeg_bytes).decode("utf-8"))
        return result

    @staticmethod
    def get_video_info(video_path: str) -> Dict[str, Any]:
        """Get video file metadata."""
        try:
            import subprocess

            cmd = [
                "ffprobe", "-v", "error",
                "-show_format", "-show_streams",
                "-of", "json",
                video_path,
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            import json
            return json.loads(result.stdout)
        except Exception as e:
            logger.warning("video_info_failed", error=str(e))
            return {}
