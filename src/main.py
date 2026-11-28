from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from loguru import logger

from api.routers import v1_api_router
from core.constants import MEDIA_MULTIPART_OVERHEAD
from core.logging import configure_loguru
from core.redis import create_redis
from core.settings import settings
from dependencies.db import async_engine, async_session_maker
from exceptions import register_exception_handlers
from middlewares import BodySizeLimitMiddleware, RequestLoggingMiddleware
from services.media.service import TOO_LARGE_ERROR_MESSAGE
from services.user import UserService
from utils.common import format_size

LIFESPAN_APP_STARTING_LOG_MESSAGE = 'Starting {} ({})'
LIFESPAN_APP_SHUTTING_DOWN_LOG_MESSAGE = 'Shutting down'
LIFESPAN_APP_STOPPED_LOG_MESSAGE = 'Application stopped'
APP_LIFESPAN_ERROR_LOG_MESSAGE = 'An error occurred while the application was running'


async def create_first_admin() -> None:
    """Create the first administrator."""
    async with async_session_maker() as session:
        await UserService(session).create_first_admin()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """FastAPI application lifespan.

    * code before ``yield`` runs on startup;
    * after it - on shutdown.
    """
    settings.media_dir.mkdir(parents=True, exist_ok=True)
    logger.info(LIFESPAN_APP_STARTING_LOG_MESSAGE, settings.title, settings.version)
    try:
        await create_first_admin()
        app.state.redis = create_redis()
        yield
    except Exception:
        logger.exception(APP_LIFESPAN_ERROR_LOG_MESSAGE)
        raise
    finally:
        logger.info(LIFESPAN_APP_SHUTTING_DOWN_LOG_MESSAGE)
        try:
            redis = getattr(app.state, 'redis', None)
            if redis is not None:
                await redis.aclose()
        finally:
            await async_engine.dispose()

    logger.info(LIFESPAN_APP_STOPPED_LOG_MESSAGE)


configure_loguru()

app = FastAPI(
    title=settings.title,
    version=settings.version,
    description=settings.description,
    lifespan=lifespan,
)


register_exception_handlers(app)
app.add_middleware(
    BodySizeLimitMiddleware,
    method='POST',
    path=f'{settings.api_v1_prefix}/media',
    max_bytes=settings.media_max_bytes + MEDIA_MULTIPART_OVERHEAD,
    message=TOO_LARGE_ERROR_MESSAGE.format(size=format_size(settings.media_max_bytes)),
)
app.add_middleware(RequestLoggingMiddleware)


app.include_router(v1_api_router)


@app.get(path='/')
async def index() -> dict[str, str]:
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
