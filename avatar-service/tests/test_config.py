"""Test config and settings."""
import pytest

from core.config import Settings


def test_default_settings():
    s = Settings()
    assert s.SERVICE_NAME == "avatar-service"
    assert s.SERVICE_PORT == 8001
    assert s.DEFAULT_FPS == 25
    assert s.DEFAULT_RESOLUTION == "512x512"


def test_resolution_parsing():
    s = Settings()
    w, h = s._parse_resolution_static("512x512")
    assert w == 512 and h == 512

    w, h = s._parse_resolution_static("256x256")
    assert w == 256 and h == 256


def test_supported_formats():
    s = Settings()
    assert "png" in s.AVATAR_FORMATS
    assert "jpg" in s.AVATAR_FORMATS
