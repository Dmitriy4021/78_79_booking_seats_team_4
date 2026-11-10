from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from .base import AppError


def register_exception_handlers(app: FastAPI) -> None:
    """Register_exception_handlers."""

    @app.exception_handler(AppError)
    async def app_logic_error_handler(
        request: Request,
        exc: AppError,
    ) -> JSONResponse:
        """Handle application errors."""
        return JSONResponse(
            status_code=exc.status_code,
            content={
                'code': exc.status_code,
                'message': exc.message,
            },
        )

    @app.exception_handler(HTTPException)
    async def http_exceptions_handler(
        request: Request,
        exc: HTTPException,
    ) -> JSONResponse:
        """Handle HTTP exceptions."""
        return JSONResponse(
            status_code=exc.status_code,
            content={
                'code': exc.status_code,
                'message': exc.detail,
            },
        )

    @app.exception_handler(RequestValidationError)
    async def request_validation_error_handler(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        """Handle request validation errors."""
        return JSONResponse(
            status_code=422,
            content={
                'code': 422,
                'message': '; \n'.join(
                    f'{error["msg"]} (field: {".".join(str(value) for value in error["loc"][1:])})'
                    for error in exc.errors()
                ),
            },
        )
