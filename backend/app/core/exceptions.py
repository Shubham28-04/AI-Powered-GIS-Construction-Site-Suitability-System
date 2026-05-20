from __future__ import annotations

from typing import Any


class AppError(Exception):
    def __init__(self, message: str, status_code: int = 400, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.details = details or {}


class ResourceNotFoundError(AppError):
    def __init__(self, message: str = "Resource not found.", details: dict[str, Any] | None = None) -> None:
        super().__init__(message=message, status_code=404, details=details)


class ConflictError(AppError):
    def __init__(self, message: str = "A conflicting resource already exists.", details: dict[str, Any] | None = None) -> None:
        super().__init__(message=message, status_code=409, details=details)


class AuthenticationError(AppError):
    def __init__(self, message: str = "Authentication is required.", details: dict[str, Any] | None = None) -> None:
        super().__init__(message=message, status_code=401, details=details)


class AuthorizationError(AppError):
    def __init__(self, message: str = "You do not have access to this resource.", details: dict[str, Any] | None = None) -> None:
        super().__init__(message=message, status_code=403, details=details)


class RateLimitError(AppError):
    def __init__(self, message: str = "Too many requests.", details: dict[str, Any] | None = None) -> None:
        super().__init__(message=message, status_code=429, details=details)


class ExternalServiceError(AppError):
    def __init__(self, message: str = "External GIS service is unavailable.", details: dict[str, Any] | None = None) -> None:
        super().__init__(message=message, status_code=503, details=details)


class ValidationError(AppError):
    def __init__(self, message: str = "Validation failed.", details: dict[str, Any] | None = None) -> None:
        super().__init__(message=message, status_code=422, details=details)
