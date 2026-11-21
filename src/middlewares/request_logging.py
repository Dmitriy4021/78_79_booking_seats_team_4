"""Logging of HTTP requests."""

import time

from fastapi import Request, Response, status
from fastapi.responses import JSONResponse
from loguru import logger
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from core.logging import log_context
from schemas.error import CustomError

REQUEST_LOG_MESSAGE = '{method} {path} -> {status_code} ({duration_ms:.1f} ms)'
REQUEST_ERROR_LOG_MESSAGE = REQUEST_LOG_MESSAGE + ': {error_message}'

UNEXPECTED_ERROR_MESSAGE = 'Internal server error'
UNEXPECTED_ERROR_LOG_MESSAGE = 'Unexpected error: {method} {path}'


def level_for_status(status_code: int) -> str:
    """Log level for a record about an HTTP response.

    5xx - ERROR, 4xx - WARNING, otherwise INFO.
    """
    if status_code >= status.HTTP_500_INTERNAL_SERVER_ERROR:
        return 'ERROR'
    if status_code >= status.HTTP_400_BAD_REQUEST:
        return 'WARNING'
    return 'INFO'


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log every HTTP request and credit all records to the right user.

    .. note::

        See the core.logging module docstring for logging workflow explanation.
    """

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        """Handle a request."""
        started_at = time.perf_counter()
        path = request.url.path

        with log_context():
            try:
                response = await call_next(request)
            except Exception:
                logger.exception(UNEXPECTED_ERROR_LOG_MESSAGE, method=request.method, path=path)
                status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
                body = CustomError(code=status_code, message=UNEXPECTED_ERROR_MESSAGE)
                response = JSONResponse(status_code=status_code, content=body.model_dump())

            error_message = getattr(request.state, 'error_message', None)  # Set by the exception handlers
            logger.log(
                level_for_status(response.status_code),
                REQUEST_LOG_MESSAGE if error_message is None else REQUEST_ERROR_LOG_MESSAGE,
                method=request.method,
                path=path,
                status_code=response.status_code,
                duration_ms=(time.perf_counter() - started_at) * 1000,
                error_message=error_message,
            )
        return response
