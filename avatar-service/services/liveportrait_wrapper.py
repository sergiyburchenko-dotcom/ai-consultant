"""LivePortrait wrapper for audio-driven avatar animation.

Uses LivePortrait's low-level wrapper for frame-by-frame animation
with synthetic motion derived from audio energy.
"""
import os
import time
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

from core.config import settings
from core.exceptions import AnimationError, ModelLoadError
from core.logging import get_logger

logger = get_logger(__name__)

# Add LivePortrait to path
LIVEPORTRAIT_DIR = "/app/models/liveportrait"
if LIVEPORTRAIT_DIR not in sys.path:
    sys.path.insert(0, LIVEPORTRAIT_DIR)


class LivePortraitWrapper:
    """
    Wrapper around LivePortrait for audio-driven avatar animation.

    Uses the low-level LivePortraitWrapper from the LivePortrait repo
    to load models and perform warping/decoding.

    For audio-driven animation:
    1. Load source image and extract appearance features
    2. Generate synthetic motion keypoints from audio energy
    3. Warp and decode each frame using appearance + motion
    4. Stitch and paste back to original frame
    """

    def __init__(self):
        self.lp_wrapper = None  # LivePortrait's low-level wrapper
        self.inference_cfg = None
        self.crop_cfg = None
        self.cropper = None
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
                os.environ["CUDA_VISIBLE_DEVICES"] = settings.CUDA_VISIBLE_DEVICES

            # Import LivePortrait components
            from src.config.inference_config import InferenceConfig
            from src.config.crop_config import CropConfig
            from src.live_portrait_wrapper import LivePortraitWrapper as LPLowLevel
            from src.utils.cropper import Cropper

            # Create configs
            self.inference_cfg = InferenceConfig()
            self.inference_cfg.flag_use_half_precision = settings.LIVEPORTRAIT_USE_HALF_PRECISION
            if settings.DEVICE == "cpu":
                self.inference_cfg.flag_force_cpu = True

            self.crop_cfg = CropConfig()

            # Initialize low-level wrapper (loads all models to GPU)
            self.lp_wrapper = LPLowLevel(inference_cfg=self.inference_cfg)
            self.cropper = Cropper(crop_cfg=self.crop_cfg)

            self.device = settings.DEVICE
            self._loaded = True

            elapsed = time.time() - start
            logger.info(
                "liveportrait_loaded",
                device=self.device,
                elapsed_seconds=round(elapsed, 2),
                half_precision=self.inference_cfg.flag_use_half_precision,
            )

        except Exception as e:
            logger.error("liveportrait_load_failed", error=str(e))
            raise ModelLoadError(f"Failed to load LivePortrait: {str(e)}")

    async def animate(
        self,
        source_image: np.ndarray,
        driving_audio: Optional[np.ndarray] = None,
        driving_frames: Optional[np.ndarray] = None,
        audio_sample_rate: int = 16000,
        fps: int = 25,
        resolution: str = "512x512",
        relative_motion: bool = True,
        paste_back: bool = False,
        enhance_lipsync: bool = True,
    ) -> Dict[str, Any]:
        """
        Animate source image using driving audio.

        Generates synthetic head motion from audio energy and uses
        LivePortrait models for warping and decoding.

        Args:
            source_image: source avatar image (H, W, 3) RGB uint8
            driving_audio: audio waveform (samples,) float32 in [-1, 1]
            driving_frames: optional driving video frames (not used for audio)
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
            import torch
            import cv2

            # Parse resolution
            out_w, out_h = self._parse_resolution(resolution)

            # Prepare source image
            source_rgb = cv2.cvtColor(source_image, cv2.COLOR_BGR2RGB) if source_image.shape[2] == 3 else source_image

            # Crop and detect face from source
            source_crop_result = self.cropper.crop_source_image(source_rgb, self.crop_cfg)
            if source_crop_result is None:
                raise AnimationError("No face detected in source image")

            # Cropper returns dict with keys:
            # M_o2c, M_c2o, img_crop, pt_crop, img_crop_256x256, lmk_crop, lmk_crop_256x256
            if isinstance(source_crop_result, dict):
                source_256 = source_crop_result["img_crop_256x256"]
                source_lmk = source_crop_result["lmk_crop_256x256"]
                M_o2c = source_crop_result["M_o2c"]
                M_c2o = source_crop_result["M_c2o"]
                source_crop_bgr = source_crop_result["img_crop"]
            else:
                source_crop_bgr = source_crop_result[0] if isinstance(source_crop_result, (list, tuple)) else source_crop_result
                source_lmk = source_crop_result[1] if isinstance(source_crop_result, (list, tuple)) and len(source_crop_result) > 1 else None
                source_256 = cv2.resize(source_crop_bgr, (256, 256))
                M_o2c = None
                M_c2o = None

            # Prepare source tensor
            x_s = self.lp_wrapper.prepare_source(source_256)

            # Extract source keypoints info
            x_s_info = self.lp_wrapper.get_kp_info(x_s)
            x_s_transformed = self.lp_wrapper.transform_keypoint(x_s_info)

            # Extract appearance feature
            feature_3d = self.lp_wrapper.extract_feature_3d(x_s)

            # Calculate number of frames from audio
            if driving_audio is not None:
                audio_duration = len(driving_audio) / audio_sample_rate
                n_frames = max(1, int(audio_duration * fps))
            else:
                n_frames = 25

            # Generate synthetic motion from audio
            motion_params = self._audio_to_motion(
                audio=driving_audio,
                sample_rate=audio_sample_rate,
                fps=fps,
                n_frames=n_frames,
            )

            # Convert motion params to tensors on the same device
            device = x_s.device
            motion_params_t = {}
            for k, v in motion_params.items():
                if isinstance(v, np.ndarray):
                    motion_params_t[k] = torch.from_numpy(v).float().to(device)
                else:
                    motion_params_t[k] = v

            # Animate each frame
            I_p_lst = []
            for i in range(n_frames):
                # Create driving keypoints from synthetic motion
                x_d_info = {
                    'scale': x_s_info['scale'] * motion_params_t['scale'][i],
                    'pitch': x_s_info['pitch'] + motion_params_t['pitch'][i],
                    'yaw': x_s_info['yaw'] + motion_params_t['yaw'][i],
                    'roll': x_s_info['roll'] + motion_params_t['roll'][i],
                    'exp': x_s_info['exp'] + motion_params_t['exp'][i],
                    't': x_s_info['t'] + motion_params_t['t'][i],
                    'kp': x_s_info['kp'],
                }

                # Transform driving keypoint
                x_d = self.lp_wrapper.transform_keypoint(x_d_info)

                # Warp and decode
                ret_dct = self.lp_wrapper.warp_decode(feature_3d, x_s_transformed, x_d)

                # Parse output to numpy
                frame = self.lp_wrapper.parse_output(ret_dct['out'])[0]  # (256, 256, 3)

                # Paste back to original
                if paste_back:
                    if M_c2o is not None:
                        frame = self._paste_back_with_matrix(
                            frame, source_rgb, M_c2o, source_256.shape[:2]
                        )
                    else:
                        frame = cv2.resize(frame, (source_crop_bgr.shape[1], source_crop_bgr.shape[0]))
                        frame = self._paste_back(
                            frame,
                            source_rgb,
                            source_lmk,
                            self.crop_cfg,
                        )

                I_p_lst.append(frame)

            # Stack frames
            frames = np.stack(I_p_lst, axis=0)

            # Resize to output resolution
            if frames.shape[1] != out_h or frames.shape[2] != out_w:
                frames_resized = np.stack([
                    cv2.resize(f, (out_w, out_h)) for f in frames
                ], axis=0)
            else:
                frames_resized = frames

            # Convert to uint8
            if frames_resized.dtype != np.uint8:
                frames_resized = (frames_resized * 255).astype(np.uint8) if frames_resized.max() <= 1.0 else frames_resized.astype(np.uint8)

            duration = len(frames_resized) / fps
            processing_time = time.time() - start

            logger.info(
                "animation_completed",
                frame_count=len(frames_resized),
                duration=round(duration, 2),
                processing_time=round(processing_time, 2),
                resolution=resolution,
                fps=fps,
                rtf=round(processing_time / duration, 3) if duration > 0 else 0,
            )

            return {
                "frames": frames_resized,
                "fps": fps,
                "duration": duration,
                "frame_count": len(frames_resized),
                "audio_used": driving_audio is not None,
                "processing_time": processing_time,
                "resolution": resolution,
            }

        except AnimationError:
            raise
        except Exception as e:
            logger.error("animation_failed", error=str(e), exc_info=True)
            raise AnimationError(f"Animation failed: {str(e)}")

    def _audio_to_motion(
        self,
        audio: Optional[np.ndarray],
        sample_rate: int,
        fps: int,
        n_frames: int,
    ) -> Dict[str, np.ndarray]:
        """
        Convert audio to synthetic motion parameters (vectorized).

        Generates smooth head motion and lip-sync from audio energy.
        """
        result = {
            'scale': np.ones(n_frames, dtype=np.float32),
            'pitch': np.zeros(n_frames, dtype=np.float32),
            'yaw': np.zeros(n_frames, dtype=np.float32),
            'roll': np.zeros(n_frames, dtype=np.float32),
            'exp': np.zeros((n_frames, 3), dtype=np.float32),
            't': np.zeros((n_frames, 3), dtype=np.float32),
        }

        if audio is None or len(audio) == 0:
            return result

        # Vectorized: compute energy per frame in one pass
        samples_per_frame = max(1, int(sample_rate / fps))
        # Pad audio to fill last frame
        padded_len = n_frames * samples_per_frame
        if len(audio) < padded_len:
            audio = np.pad(audio, (0, padded_len - len(audio)))
        # Reshape into (n_frames, samples_per_frame) and compute RMS energy
        audio_matrix = audio[:padded_len].reshape(n_frames, samples_per_frame)
        energy = np.sqrt(np.mean(audio_matrix ** 2, axis=1)).astype(np.float32)

        # Lip-sync from energy (vectorized)
        mouth_open = np.clip(energy * 8.0, 0, 1)
        result['exp'][:, 0] = mouth_open * 0.1   # mouth
        result['exp'][:, 1] = mouth_open * 0.05  # jaw

        # Time-based head motion (vectorized)
        t = np.arange(n_frames, dtype=np.float32) / max(1, n_frames)
        phase = t * 2 * np.pi

        result['yaw'] = (0.05 * np.sin(phase * 0.3)).astype(np.float32)
        result['pitch'] = (0.03 * np.sin(phase * 0.5)).astype(np.float32)
        result['roll'] = (0.02 * np.sin(phase * 0.7)).astype(np.float32)
        result['scale'] = (1.0 + 0.005 * np.sin(phase * 0.2)).astype(np.float32)
        result['t'][:, 0] = (0.01 * np.sin(phase * 0.4)).astype(np.float32)
        result['t'][:, 1] = (0.005 * np.cos(phase * 0.6)).astype(np.float32)

        # Apply smoothing
        kernel_size = max(3, fps // 5)
        if kernel_size % 2 == 0:
            kernel_size += 1
        for key in ['yaw', 'pitch', 'roll', 'exp', 't']:
            if result[key].ndim == 1:
                result[key] = self._smooth_1d(result[key], kernel_size)
            else:
                for c in range(result[key].shape[1]):
                    result[key][:, c] = self._smooth_1d(result[key][:, c], kernel_size)

        return result

    @staticmethod
    def _smooth_1d(signal: np.ndarray, kernel_size: int) -> np.ndarray:
        """Simple moving average smoothing."""
        if len(signal) < kernel_size:
            return signal
        kernel = np.ones(kernel_size) / kernel_size
        smoothed = np.convolve(signal, kernel, mode='same')
        return smoothed.astype(signal.dtype)

    @staticmethod
    def _get_rotation_matrix(pitch, yaw, roll):
        """Get rotation matrix from euler angles."""
        import torch
        from src.utils.camera import get_rotation_matrix
        return get_rotation_matrix(pitch, yaw, roll)

    def _paste_back_with_matrix(
        self,
        frame_crop: np.ndarray,
        source_full: np.ndarray,
        M_c2o: np.ndarray,
        crop_size: tuple,
    ) -> np.ndarray:
        """Paste cropped frame back using the crop-to-original transform matrix."""
        try:
            import cv2

            h, w = source_full.shape[:2]
            crop_h, crop_w = crop_size

            # Resize frame crop to original crop size
            frame_resized = cv2.resize(frame_crop, (crop_w, crop_h), interpolation=cv2.INTER_LANCZOS4)

            # Inverse warp using M_o2c inverse (M_c2o maps crop→original)
            # Use cv2.warpAffine with M_c2o to paste back
            result = source_full.copy()

            # Create a mask for the crop region
            mask = np.ones((crop_h, crop_w), dtype=np.float32)
            blur_size = max(3, min(crop_h, crop_w) // 8)
            if blur_size % 2 == 0:
                blur_size += 1
            mask = cv2.GaussianBlur(mask, (blur_size, blur_size), 0)

            # Ensure M_c2o is 2x3 for cv2.warpAffine (cropper returns 3x3)
            M_affine = M_c2o[:2, :].astype(np.float32) if M_c2o.shape[0] == 3 else M_c2o.astype(np.float32)

            # Apply warp affine with M_affine
            warped_frame = cv2.warpAffine(
                frame_resized, M_affine, (w, h),
                flags=cv2.INTER_LANCZOS4,
                borderMode=cv2.BORDER_CONSTANT,
                borderValue=0,
            )
            warped_mask = cv2.warpAffine(
                (mask * 255).astype(np.uint8), M_affine, (w, h),
                flags=cv2.INTER_NEAREST,
                borderMode=cv2.BORDER_CONSTANT,
                borderValue=0,
            )

            # Blend
            mask_3ch = (warped_mask / 255.0)[:, :, np.newaxis]
            result = (result * (1 - mask_3ch) + warped_frame * mask_3ch).astype(np.uint8)

            return result
        except Exception as e:
            logger.warning("paste_back_with_matrix_failed", error=str(e))
            return source_full

    def _paste_back(
        self,
        frame_crop: np.ndarray,
        source_full: np.ndarray,
        source_lmk: np.ndarray,
        crop_cfg,
    ) -> np.ndarray:
        """Paste cropped frame back to original image."""
        try:
            import cv2
            from src.utils.crop import prepare_paste_back, paste_back

            h, w = source_full.shape[:2]
            # Use simple resize-based paste back as fallback
            crop_h, crop_w = frame_crop.shape[:2]

            # Get bounding box from landmarks
            x_min = int(max(0, source_lmk[:, 0].min() - 10))
            x_max = int(min(w, source_lmk[:, 0].max() + 10))
            y_min = int(max(0, source_lmk[:, 1].min() - 10))
            y_max = int(min(h, source_lmk[:, 1].max() + 10))

            bw = x_max - x_min
            bh = y_max - y_min

            if bw <= 0 or bh <= 0:
                return source_full

            # Resize crop to bounding box
            frame_resized = cv2.resize(frame_crop, (bw, bh), interpolation=cv2.INTER_LANCZOS4)

            # Create mask for smooth blending
            mask = np.ones((bh, bw), dtype=np.float32)
            blur_size = max(3, min(bw, bh) // 8)
            if blur_size % 2 == 0:
                blur_size += 1
            mask = cv2.GaussianBlur(mask, (blur_size, blur_size), 0)

            # Blend
            result = source_full.copy()
            mask_3ch = mask[:, :, np.newaxis]
            region = result[y_min:y_max, x_min:x_max].astype(np.float32)
            frame_f = frame_resized.astype(np.float32)
            blended = region * (1 - mask_3ch) + frame_f * mask_3ch
            result[y_min:y_max, x_min:x_max] = blended.astype(np.uint8)

            return result
        except Exception as e:
            logger.warning("paste_back_failed", error=str(e))
            return source_full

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
        self.lp_wrapper = None
        self.cropper = None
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
