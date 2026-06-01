"""Test video handler."""
import numpy as np
import pytest


def test_parse_resolution():
    from services.video_handler import VideoHandler

    w, h = VideoHandler._parse_resolution("512x512")
    assert w == 512 and h == 512

    w, h = VideoHandler._parse_resolution("1280x720")
    assert w == 1280 and h == 720

    # Bad format → default
    w, h = VideoHandler._parse_resolution("invalid")
    assert w == 512 and h == 512


def test_frame_to_jpeg_bytes():
    from services.video_handler import VideoHandler

    frame = np.zeros((100, 100, 3), dtype=np.uint8)
    frame[20:80, 20:80, 0] = 200  # red square

    jpeg_bytes = VideoHandler.frame_to_jpeg_bytes(frame, quality=80)
    assert isinstance(jpeg_bytes, bytes)
    assert len(jpeg_bytes) > 0
    # JPEG starts with 0xFFD8
    assert jpeg_bytes[:2] == b"\xff\xd8"


def test_frames_to_base64_stream():
    from services.video_handler import VideoHandler

    frames = np.zeros((3, 64, 64, 3), dtype=np.uint8)
    frames[0, :, :, 0] = 255
    frames[1, :, :, 1] = 255
    frames[2, :, :, 2] = 255

    b64_list = VideoHandler.frames_to_base64_stream(frames, quality=60)
    assert len(b64_list) == 3
    for b64 in b64_list:
        assert isinstance(b64, str)
        assert len(b64) > 0
