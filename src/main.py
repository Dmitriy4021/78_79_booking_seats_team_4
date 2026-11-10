from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from loguru import logger
from starlette.exceptions import HTTPException

from api.routers import v1_api_router
from exceptions import AppError

from core.db import async_engine
from core.logging import configure_loguru
from core.settings import settings

LIFESPAN_APP_STARTING_LOG_MESSAGE = 'Starting {} ({})'
LIFESPAN_APP_SHUTTING_DOWN_LOG_MESSAGE = 'Shutting down'
LIFESPAN_APP_STOPPED_LOG_MESSAGE = 'Application stopped'


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """FastAPI application lifespan.

    * code before ``yield`` runs on startup;
    * after it - on shutdown.
    """
    logger.info(LIFESPAN_APP_STARTING_LOG_MESSAGE, settings.title, settings.version)
    yield
    logger.info(LIFESPAN_APP_SHUTTING_DOWN_LOG_MESSAGE)
    await async_engine.dispose()
    logger.info(LIFESPAN_APP_STOPPED_LOG_MESSAGE)


configure_loguru()

app = FastAPI(
    title=settings.title,
    version=settings.version,
    description=settings.description,
    lifespan=lifespan,
)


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


app.include_router(v1_api_router)


@app.get(path='/')
async def index() -> dict:
    """Index page.

    Shows basic information about the application.
    """
    return {
        'app': f'{settings.title} ({settings.version})',
        'description': settings.description,
        'status': 'OK',
    }


if __name__ == '__main__':
    uvicorn.run(app, host='0.0.0.0', port=8000, log_config=None)
