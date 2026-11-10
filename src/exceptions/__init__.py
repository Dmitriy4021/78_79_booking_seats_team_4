"""Application errors and their handlers."""

from .base import (
    AppError,
    BadRequestError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
    UnprocessableError,
)
from .error_handlers import register_exception_handlers

__all__ = [
    'AppError',
    'BadRequestError',
    'ForbiddenError',
    'NotFoundError',
    'UnauthorizedError',
    'UnprocessableError',
    'register_exception_handlers',
]
