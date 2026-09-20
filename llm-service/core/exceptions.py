"""Custom exceptions for LLM Service."""


class AppException(Exception):
    """Base application exception."""

    status_code: int = 500
    error_code: str = "internal_error"

    def __init__(self, message: str, details: dict | None = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)


class ModelNotFoundError(AppException):
    status_code = 404
    error_code = "model_not_found"


class ModelLoadError(AppException):
    status_code = 503
    error_code = "model_load_error"


class GenerationError(AppException):
    status_code = 500
    error_code = "generation_error"


class OllamaUnavailableError(AppException):
    status_code = 503
    error_code = "ollama_unavailable"


class ValidationError(AppException):
    status_code = 422
    error_code = "validation_error"
