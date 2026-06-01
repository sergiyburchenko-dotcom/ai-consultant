"""Test audio2video pipeline."""
import numpy as np
import pytest
import pytest_asyncio


@pytest.mark.asyncio
async def test_resample_audio_same_rate():
    from services.audio2video_pipeline import Audio2VideoPipeline

    audio = np.random.randn(16000).astype(np.float32)
    result = await Audio2VideoPipeline._resample_audio(audio, 16000, 16000)
    assert np.array_equal(audio, result)


@pytest.mark.asyncio
async def test_resample_audio_upsample():
    from services.audio2video_pipeline import Audio2VideoPipeline

    audio = np.ones(1000, dtype=np.float32)
    result = await Audio2VideoPipeline._resample_audio(audio, 8000, 16000)
    # Should be ~2x length
    assert 1900 <= len(result) <= 2100


@pytest.mark.asyncio
async def test_resample_audio_downsample():
    from services.audio2video_pipeline import Audio2VideoPipeline

    audio = np.ones(2000, dtype=np.float32)
    result = await Audio2VideoPipeline._resample_audio(audio, 16000, 8000)
    assert 900 <= len(result) <= 1100


@pytest.mark.asyncio
async def test_pipeline_initialize():
    """Test that pipeline initializes (with simulation if LivePortrait not installed)."""
    from services.audio2video_pipeline import Audio2VideoPipeline

    pipeline = Audio2VideoPipeline()
    await pipeline.initialize()

    assert pipeline.is_initialized()
    await pipeline.shutdown()
    assert not pipeline.is_initialized()


@pytest.mark.asyncio
async def test_animate_from_audio_with_simulation(sample_audio, mock_avatar_manager, tmp_path):
    """Test full animation with simulated LivePortrait."""
    from services.audio2video_pipeline import Audio2VideoPipeline
    from services.avatar_manager import AvatarManager
    import cv2
    from services import avatar_manager as am_module

    audio, sr = sample_audio

    # Create a test avatar
    img = np.zeros((512, 512, 3), dtype=np.uint8)
    img[100:400, 150:350] = [200, 180, 160]
    avatar_path = tmp_path / "consultant_avatar.png"
    cv2.imwrite(str(avatar_path), cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
    mock_avatar_manager.assets_dir = tmp_path
    mock_avatar_manager.clear_cache()

    pipeline = Audio2VideoPipeline()
    await pipeline.initialize()

    try:
        result = await pipeline.animate_from_audio(
            audio=audio,
            sample_rate=sr,
            avatar_id="consultant_avatar",
            fps=10,  # lower for speed
            resolution="256x256",
        )

        assert result["frame_count"] > 0
        assert result["fps"] == 10
        assert result["frames"].shape[0] == result["frame_count"]
        assert result["frames"].shape[1:3] == (256, 256)
    finally:
        await pipeline.shutdown()
