"""Custom exceptions."""


class AppException(Exception):
    """Base application exception."""

    status_code: int = 500
    error_code: str = "internal_error"

    def __init__(self, message: str, details: dict | None = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)


class AvatarServiceError(AppException):
    """Generic avatar service error."""
    status_code = 500
    error_code = "avatar_service_error"


class ModelLoadError(AppException):
    status_code = 503
    error_code = "model_load_error"


class AnimationError(AppException):
    status_code = 500
    error_code = "animation_error"


class VideoProcessingError(AppException):
    status_code = 400
    error_code = "video_processing_error"


class AvatarNotFoundError(AppException):
    status_code = 404
    error_code = "avatar_not_found"


class ValidationError(AppException):
    status_code = 422
    error_code = "validation_error"
