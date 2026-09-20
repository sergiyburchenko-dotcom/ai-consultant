"""Custom exceptions."""


class AppException(Exception):
    """Base application exception."""

    status_code: int = 500
    error_code: str = "internal_error"

    def __init__(self, message: str, details: dict | None = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)


class NotFoundError(AppException):
    status_code = 404
    error_code = "not_found"


class ValidationError(AppException):
    status_code = 422
    error_code = "validation_error"


class AuthenticationError(AppException):
    status_code = 401
    error_code = "authentication_error"


class AuthorizationError(AppException):
    status_code = 403
    error_code = "authorization_error"


class ConflictError(AppException):
    status_code = 409
    error_code = "conflict"


class RateLimitError(AppException):
    status_code = 429
    error_code = "rate_limit_exceeded"


class ServiceUnavailableError(AppException):
    status_code = 503
    error_code = "service_unavailable"


class AgentError(AppException):
    status_code = 502
    error_code = "agent_error"
