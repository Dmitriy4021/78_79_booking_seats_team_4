from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from .base import AppError


def _error_handler_response(
    request: Request,
    status_code: int,
    message: str,
) -> JSONResponse:
    """Create a unified error response.

    The message is also put on ``request.state`` for ``RequestLoggingMiddleware`` that logs the request.
    """
    request.state.error_message = message
    return JSONResponse(
        status_code=status_code,
        content={
            'code': status_code,
            'message': message,
        },
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Attach all exception handlers to the application.

    To avoid double logging - handlers don't log anything themselves:
    * ``RequestLoggingMiddleware`` logs the request once (with the error message).
    * Unexpected errors are logged and turned into 500 by that middleware too.
    """

    @app.exception_handler(AppError)
    async def app_logic_error_handler(request: Request, exc: AppError) -> JSONResponse:
        """Handle application errors."""
        return _error_handler_response(
            request,
            status_code=exc.status_code,
            message=exc.message,
        )

    @app.exception_handler(HTTPException)
    async def http_exceptions_handler(request: Request, exc: HTTPException) -> JSONResponse:
        """Handle HTTP exceptions."""
        return _error_handler_response(
            request,
            status_code=exc.status_code,
            message=str(exc.detail),
        )

    @app.exception_handler(RequestValidationError)
    async def request_validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        """Handle request validation errors."""
        error_message = '; \n'.join(
            f'{error["msg"]} (field: {".".join(str(value) for value in error["loc"][1:])})'
            for error in exc.errors()
        )
        return _error_handler_response(
            request,
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            message=error_message,
        )
