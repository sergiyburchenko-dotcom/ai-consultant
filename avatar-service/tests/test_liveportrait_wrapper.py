"""Test LivePortrait wrapper."""
import numpy as np
import pytest
import pytest_asyncio


@pytest.mark.asyncio
async def test_wrapper_load():
    """Wrapper should load (with simulation fallback)."""
    from services.liveportrait_wrapper import LivePortraitWrapper

    wrapper = LivePortraitWrapper()
    await wrapper.load()
    assert wrapper.is_loaded()
    assert wrapper.device is not None


@pytest.mark.asyncio
async def test_wrapper_animate():
    """Test animation with simulated model."""
    from services.liveportrait_wrapper import LivePortraitWrapper

    wrapper = LivePortraitWrapper()
    await wrapper.load()

    source = np.ones((256, 256, 3), dtype=np.uint8) * 200
    audio = np.random.randn(16000).astype(np.float32) * 0.1

    result = await wrapper.animate(
        source_image=source,
        driving_audio=audio,
        audio_sample_rate=16000,
        fps=10,
        resolution="256x256",
    )

    assert "frames" in result
    assert result["frame_count"] > 0
    assert result["fps"] == 10
    assert result["frames"].shape[1:3] == (256, 256)


def test_parse_resolution():
    from services.liveportrait_wrapper import LivePortraitWrapper

    w, h = LivePortraitWrapper._parse_resolution("640x480")
    assert w == 640 and h == 480

    w, h = LivePortraitWrapper._parse_resolution(None)
    assert w == 512 and h == 512  # default


def test_generate_keypoints_shape():
    from services.liveportrait_wrapper import LivePortraitWrapper

    kps = LivePortraitWrapper()._generate_keypoints(
        head_yaw=5.0,
        head_pitch=2.0,
        mouth_open=0.5,
    )
    assert kps.shape == (66, 2)
    assert kps.dtype == np.float32
