"""Test Pydantic schemas."""
import pytest
from pydantic import ValidationError as PydanticValidationError

from models.schemas import (
    AnimationRequest,
    AnimationResult,
    AvatarCreate,
    AvatarInfo,
    AvatarList,
    WebRTCAnswer,
    WebRTCOffer,
    WebRTCIceCandidate,
)


def test_animation_request_defaults():
    req = AnimationRequest(audio_base64="dGVzdA==")
    assert req.fps == 25
    assert req.resolution == "512x512"
    assert req.enhance_lipsync is True


def test_animation_request_custom():
    req = AnimationRequest(
        audio_base64="dGVzdA==",
        avatar_id="custom_avatar",
        fps=30,
        resolution="720x720",
        enhance_lipsync=False,
    )
    assert req.avatar_id == "custom_avatar"
    assert req.fps == 30


def test_animation_result_creation():
    r = AnimationResult(
        job_id="abc123",
        avatar_id="test",
        frame_count=100,
        duration=4.0,
        audio_duration=4.0,
        fps=25,
        resolution="512x512",
        processing_time=1.5,
        rtf=0.375,
    )
    assert r.job_id == "abc123"
    assert r.frame_count == 100
    assert r.preview_frames_base64 == []


def test_avatar_info():
    info = AvatarInfo(
        id="test_avatar",
        name="Test Avatar",
        image_url="/static/avatars/test_avatar.png",
    )
    assert info.id == "test_avatar"
    assert info.is_default is False


def test_avatar_list():
    avatars = [
        AvatarInfo(id="a1", name="Avatar 1", image_url="/a1.png"),
        AvatarInfo(id="a2", name="Avatar 2", image_url="/a2.png"),
    ]
    lst = AvatarList(avatars=avatars, total=2)
    assert lst.total == 2
    assert len(lst.avatars) == 2


def test_webrtc_offer():
    offer = WebRTCOffer(sdp="v=0\r\n...", type="offer")
    assert offer.type == "offer"


def test_webrtc_answer():
    answer = WebRTCAnswer(sdp="v=0\r\n...", type="answer", session_id="sid1")
    assert answer.session_id == "sid1"


def test_webrtc_ice_candidate():
    ice = WebRTCIceCandidate(
        candidate="candidate:1 1 udp 2113937151 192.0.2.1 12345 typ host",
        sdpMid="0",
        sdpMLineIndex=0,
    )
    assert ice.sdpMid == "0"
