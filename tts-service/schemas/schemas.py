"""Pydantic schemas for tts-service API."""
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class BaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class SynthesisRequest(BaseSchema):
    text: str = Field(..., min_length=1, max_length=5000)
    speaker: Optional[str] = None
    language: str = "uk"
    sample_rate: int = 48000
    speed: float = Field(default=1.0, ge=0.5, le=2.0)
    pitch: float = Field(default=1.0, ge=0.5, le=2.0)
    emotion: Optional[str] = None
    output_format: str = Field(default="wav", pattern="^(wav|mp3|opus|ogg|pcm)$")
    format: Optional[str] = Field(default=None, pattern="^(wav|mp3|opus|pcm)$")
    stream: bool = False
    put_accent: bool = True
    put_yo: bool = True


class SynthesisResult(BaseSchema):
    audio_base64: str
    sample_rate: int
    duration: float
    speaker: str
    text_length: int
    processing_time: float
    format: str = "wav"
    audio_url: Optional[str] = None
    model_version: Optional[str] = None


class SpeakerInfo(BaseSchema):
    id: str
    name: str
    gender: Optional[str] = None
    language: Optional[str] = None
    sample_url: Optional[str] = None
    is_default: bool = False
    description: Optional[str] = None


class SpeakersResponse(BaseSchema):
    speakers: List[SpeakerInfo]
    default: Optional[str] = None
    total: int
