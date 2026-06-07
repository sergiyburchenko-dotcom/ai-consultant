"""Schemas package: Pydantic schemas for avatar-service API."""
from .schemas import (
    AnimationRequest,
    AnimationResult,
    AnimationStreamChunk,
    AvatarCreate,
    AvatarInfo,
    AvatarList,
    WebRTCAnswer,
    WebRTCOffer,
    WebRTCIceCandidate,
)

__all__ = [
    "AnimationRequest",
    "AnimationResult",
    "AnimationStreamChunk",
    "AvatarCreate",
    "AvatarInfo",
    "AvatarList",
    "WebRTCAnswer",
    "WebRTCOffer",
    "WebRTCIceCandidate",
]
