"""Pydantic schemas for stt-service API."""
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class BaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class TranscriptionWord(BaseSchema):
    word: str
    start: float
    end: float
    probability: Optional[float] = None


class TranscriptionSegment(BaseSchema):
    id: int
    start: float
    end: float
    text: str
    words: List[TranscriptionWord] = Field(default_factory=list)
    temperature: Optional[float] = None
    avg_logprob: Optional[float] = None
    compression_ratio: Optional[float] = None
    no_speech_prob: Optional[float] = None


class TranscriptionResult(BaseSchema):
    text: str
    language: Optional[str] = None
    duration: Optional[float] = None
    segments: List[TranscriptionSegment] = Field(default_factory=list)
    words: List[TranscriptionWord] = Field(default_factory=list)
    total_time: Optional[float] = None
    model: Optional[str] = None
