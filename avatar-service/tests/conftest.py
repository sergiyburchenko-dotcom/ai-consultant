"""Test configuration and shared fixtures."""
import asyncio
import io
import os
import sys
from pathlib import Path

import numpy as np
import pytest
import pytest_asyncio

# Add parent dir to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def sample_audio():
    """Generate 1 second of synthetic audio (sine wave)."""
    sample_rate = 16000
    duration = 1.0
    t = np.linspace(0, duration, int(sample_rate * duration), dtype=np.float32)
    audio = 0.5 * np.sin(2 * np.pi * 440 * t)
    return audio, sample_rate


@pytest.fixture
def sample_image():
    """Generate a 256x256 synthetic image."""
    h, w = 256, 256
    img = np.zeros((h, w, 3), dtype=np.uint8)
    # Simple gradient
    for i in range(h):
        img[i, :, 0] = i % 256
        img[i, :, 1] = (i * 2) % 256
        img[i, :, 2] = (i * 3) % 256
    return img


@pytest.fixture
def temp_avatar(tmp_path):
    """Create temporary avatar file."""
    img = np.zeros((512, 512, 3), dtype=np.uint8)
    img[100:400, 150:350] = [200, 180, 160]  # face area
    try:
        import cv2
        path = tmp_path / "test_avatar.jpg"
        cv2.imwrite(str(path), cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
    except ImportError:
        from PIL import Image
        path = tmp_path / "test_avatar.png"
        Image.fromarray(img).save(path)
    return path


@pytest_asyncio.fixture
async def mock_avatar_manager(tmp_path, monkeypatch):
    """Patch avatar manager to use temp dir."""
    from services.avatar_manager import AvatarManager
    from services import avatar_manager as am_module

    manager = AvatarManager()
    manager.assets_dir = tmp_path
    monkeypatch.setattr(am_module, "avatar_manager", manager)
    return manager
