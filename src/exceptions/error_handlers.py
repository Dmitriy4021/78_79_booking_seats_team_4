from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from loguru import logger
from starlette.exceptions import HTTPException

from .base import AppError

APP_ERROR_LOG_MESSAGE = '{method} {path}: {error_message} (status_code={status_code})'
VALIDATION_ERROR_LOG_MESSAGE = 'Request validation failed: {error_message}'
UNEXPECTED_ERROR_MESSAGE = 'Internal server error'
UNEXPECTED_ERROR_LOG_MESSAGE = 'Unexpected error: {method} {path}'


def _error_handler_response(
    status_code: int,
    message: str,
) -> JSONResponse:
    """Create a unified error response."""
    return JSONResponse(
        status_code=status_code,
        content={
            'code': status_code,
            'message': message,
        },
    )


def _log_error(
    request: Request,
    message: str,
    status_code: int,
) -> None:
    """Log an application error."""
    logger.warning(
        APP_ERROR_LOG_MESSAGE,
        method=request.method,
        path=request.url.path,
        error_message=message,
        status_code=status_code,
    )


async def app_logic_error_handler(
    request: Request,
    exc: AppError,
) -> JSONResponse:
    """Handle application errors."""
    _log_error(request, exc.message, exc.status_code)
    return _error_handler_response(
        status_code=exc.status_code,
        message=exc.message,
    )


async def http_exceptions_handler(
    request: Request,
    exc: HTTPException,
) -> JSONResponse:
    """Handle HTTP exceptions."""
    _log_error(request, str(exc.detail), exc.status_code)
    return _error_handler_response(
        status_code=exc.status_code,
        message=exc.detail,
    )


async def request_validation_error_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Handle request validation errors."""
    error_message = '; \n'.join(
        f'{error["msg"]} (field: {".".join(str(value) for value in error["loc"][1:])})'
        for error in exc.errors()
    )
    logger.warning(
        VALIDATION_ERROR_LOG_MESSAGE,
        error_message=error_message,
    )
    return _error_handler_response(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        message=error_message,
    )


async def unexpected_error_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    """Handle unexpected errors."""
    logger.opt(exception=exc).error(
        UNEXPECTED_ERROR_LOG_MESSAGE,
        method=request.method,
        path=request.url.path,
    )
    return _error_handler_response(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        message=UNEXPECTED_ERROR_MESSAGE,
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Attach all exception handlers to the application."""
    app.add_exception_handler(
        AppError,
        app_logic_error_handler,
    )  # type: ignore
    app.add_exception_handler(
        HTTPException,
        http_exceptions_handler,
    )  # type: ignore
    app.add_exception_handler(
        RequestValidationError,
        request_validation_error_handler,
    )  # type: ignore
    app.add_exception_handler(
        Exception,
        unexpected_error_handler,
    )  # type: ignore
