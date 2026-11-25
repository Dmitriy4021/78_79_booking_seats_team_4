"""Base application errors.

Services should raise subclasses of the errors in this module (not a generic ``HTTPException`` or something).
"""

from fastapi import status


class AppError(Exception):
    """Base class for all expected (business-level) errors."""

    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR
    default_message: str = 'Internal server error'

    def __init__(self, message: str | None = None) -> None:
        self.message = message or self.default_message
        super().__init__(self.message)


class BadRequestError(AppError):
    """400: bad request."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_message = 'Bad request'


class UnauthorizedError(AppError):
    """401: user is unauthorized."""

    status_code = status.HTTP_401_UNAUTHORIZED
    default_message = 'Unauthorized'


class ForbiddenError(AppError):
    """403: user is authorized but forbidden to do this."""

    status_code = status.HTTP_403_FORBIDDEN
    default_message = 'Forbidden'


class NotFoundError(AppError):
    """404: not found."""

    status_code = status.HTTP_404_NOT_FOUND
    default_message = 'Not found'


class ConflictError(AppError):
    """409: the requested operation conflicts with the current state."""

    status_code: int = status.HTTP_409_CONFLICT
    default_message = 'Conflict'


class UnprocessableError(AppError):
    """422: the content is valid but could not be processed."""

    status_code = status.HTTP_422_UNPROCESSABLE_CONTENT
    default_message = 'Unprocessable content'
