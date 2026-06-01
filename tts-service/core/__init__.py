"""Core module."""
from core.config import settings, get_settings
from core.logging import setup_logging, get_logger
from core.exceptions import (
    AppException,
    ModelLoadError,
    SynthesisError,
    AudioProcessingError,
    ValidationError,
    SpeakerNotFoundError,
)

__all__ = [
    "settings",
    "get_settings",
    "setup_logging",
    "get_logger",
    "AppException",
    "ModelLoadError",
    "SynthesisError",
    "AudioProcessingError",
    "ValidationError",
    "SpeakerNotFoundError",
]
