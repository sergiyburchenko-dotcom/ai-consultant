"""Pydantic schemas for stt-service API."""

from pydantic import BaseModel, ConfigDict, Field


class BaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class TranscriptionWord(BaseSchema):
    word: str
    start: float
    end: float
    probability: float | None = None


class TranscriptionSegment(BaseSchema):
    id: int
    start: float
    end: float
    text: str
    words: list[TranscriptionWord] = Field(default_factory=list)
    temperature: float | None = None
    avg_logprob: float | None = None
    compression_ratio: float | None = None
    no_speech_prob: float | None = None


class TranscriptionResult(BaseSchema):
    text: str
    language: str | None = None
    duration: float | None = None
    segments: list[TranscriptionSegment] = Field(default_factory=list)
    words: list[TranscriptionWord] = Field(default_factory=list)
    total_time: float | None = None
    model: str | None = None
