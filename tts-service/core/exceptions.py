"""Custom exceptions."""


class AppException(Exception):
    """Base application exception."""

    status_code: int = 500
    error_code: str = "internal_error"

    def __init__(self, message: str, details: dict | None = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)


class ModelLoadError(AppException):
    status_code = 503
    error_code = "model_load_error"


class SynthesisError(AppException):
    status_code = 500
    error_code = "synthesis_error"


class AudioProcessingError(AppException):
    status_code = 400
    error_code = "audio_processing_error"


class ValidationError(AppException):
    status_code = 422
    error_code = "validation_error"


class SpeakerNotFoundError(AppException):
    status_code = 404
    error_code = "speaker_not_found"
