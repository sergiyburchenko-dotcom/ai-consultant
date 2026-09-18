"""Pydantic schemas for avatar-service API."""

from pydantic import BaseModel, ConfigDict, Field


class BaseSchema(BaseModel):
    """Base schema with common configuration."""

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        str_strip_whitespace=True,
    )


class AnimationRequest(BaseSchema):
    """Request to animate an avatar from audio."""

    audio_base64: str = Field(..., description="Base64-encoded audio data (WAV/MP3)")
    avatar_id: str | None = Field(default=None, description="Avatar ID (uses default if None)")
    fps: int = Field(default=25, ge=1, le=60, description="Output video FPS")
    resolution: str = Field(default="512x512", description="Output resolution WxH")
    enhance_lipsync: bool = Field(default=True, description="Apply Wav2Lip enhancement")
    callback_url: str | None = Field(default=None, description="Optional webhook for async result")


class AnimationResult(BaseSchema):
    """Result of avatar animation."""

    job_id: str
    avatar_id: str
    frame_count: int
    duration: float
    audio_duration: float
    fps: int
    resolution: str
    processing_time: float
    rtf: float
    video_url: str | None = None
    preview_frames_base64: list[str] = Field(default_factory=list)


class AnimationStreamChunk(BaseSchema):
    """Chunk of streaming animation result."""

    job_id: str
    chunk_index: int
    frame_data_base64: str
    timestamp: float
    is_last: bool = False


class AvatarCreate(BaseSchema):
    """Create a new avatar."""

    name: str = Field(..., min_length=1, max_length=100)
    image_base64: str = Field(..., description="Base64-encoded avatar image")
    description: str | None = None


class AvatarInfo(BaseSchema):
    """Avatar information."""

    id: str
    name: str
    image_url: str
    is_default: bool = False
    description: str | None = None
    created_at: str | None = None


class AvatarList(BaseSchema):
    """List of avatars."""

    avatars: list[AvatarInfo]
    total: int


class WebRTCOffer(BaseSchema):
    """WebRTC SDP offer."""

    sdp: str
    type: str
    avatar_id: str | None = None


class WebRTCAnswer(BaseSchema):
    """WebRTC SDP answer."""

    sdp: str
    type: str
    session_id: str


class WebRTCIceCandidate(BaseSchema):
    """WebRTC ICE candidate."""

    candidate: str
    sdpMid: str | None = None
    sdpMLineIndex: int | None = None
    usernameFragment: str | None = None


class VRMAvatarInfo(BaseSchema):
    """VRM 3D avatar information."""

    id: str
    name: str
    description: str | None = None
    filename: str
    size_bytes: int
    created_at: str | None = None
    preview_url: str | None = None


class VRMAvatarList(BaseSchema):
    """List of VRM avatars."""

    avatars: list[VRMAvatarInfo]
    total: int


class VRMUploadResponse(BaseSchema):
    """Response after VRM upload."""

    id: str
    name: str
    description: str | None = None
    filename: str
    size_bytes: int
    created_at: str | None = None
    preview_url: str | None = None
