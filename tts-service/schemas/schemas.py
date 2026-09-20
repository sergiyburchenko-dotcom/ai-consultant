"""Pydantic schemas for tts-service API."""

from pydantic import BaseModel, ConfigDict, Field


class BaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class SynthesisRequest(BaseSchema):
    text: str = Field(..., min_length=1, max_length=5000)
    speaker: str | None = None
    language: str = "uk"
    sample_rate: int = 48000
    speed: float = Field(default=1.0, ge=0.5, le=2.0)
    pitch: float = Field(default=1.0, ge=0.5, le=2.0)
    emotion: str | None = None
    output_format: str = Field(default="wav", pattern="^(wav|mp3|opus|ogg|pcm)$")
    format: str | None = Field(default=None, pattern="^(wav|mp3|opus|pcm)$")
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
    audio_url: str | None = None
    model_version: str | None = None


class SpeakerInfo(BaseSchema):
    id: str
    name: str
    gender: str | None = None
    language: str | None = None
    sample_url: str | None = None
    is_default: bool = False
    description: str | None = None


class SpeakersResponse(BaseSchema):
    speakers: list[SpeakerInfo]
    default: str | None = None
    total: int
