import inspect
import logging
import sys
from collections.abc import Generator
from contextlib import contextmanager

from loguru import logger

from core.constants import (
    ENCODING,
    LOG_FILE_NAME,
    SYSTEM_USERNAME,
    SYSTEM_USER_ID,
)
from core.settings import settings

FILE_LOGGING_SETUP_ERROR_LOG_MESSAGE = 'Could not setup file logging, problem with {}: {}'

LOG_FORMAT = (
    '{time:YYYY-MM-DD HH:mm:ss.SSS} | '
    '{level: <8} | '
    '{extra[username]} ({extra[user_id]}) | '
    '{name}:{function}:{line} - {message}'
)


@contextmanager
def user_log_context(username: str, user_id: object) -> Generator[None]:
    """Add the user to every log record written inside the context.

    Outside of such a block the user is assumed "SYSTEM".
    """
    with logger.contextualize(username=username, user_id=str(user_id)):
        yield


class InterceptHandler(logging.Handler):
    """Redirect records from the standard logging module to loguru.

    Internally, uvicorn and FastAPI utilize standard logging module so we have to do an extra setup
    to intercept it.
    """

    # Source: https://loguru.readthedocs.io/en/stable/overview.html#entirely-compatible-with-standard-logging

    def emit(self, record: logging.LogRecord) -> None:
        """Forward a standard library log record to loguru."""
        # Get corresponding Loguru level if it exists.
        level: str | int
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        # Find caller from where originated the logged message.
        frame, depth = inspect.currentframe(), 0
        while frame and (depth == 0 or frame.f_code.co_filename == logging.__file__):
            frame = frame.f_back
            depth += 1

        logger.opt(depth=depth, exception=record.exc_info).log(level, record.getMessage())


def configure_loguru(file_name: str = LOG_FILE_NAME) -> None:
    """Configure console and rotating file logging for the current process."""
    logger.remove()
    logger.configure(extra={'username': SYSTEM_USERNAME, 'user_id': SYSTEM_USER_ID})

    # Console logging
    logger.add(sys.stderr, level=settings.log_level, format=LOG_FORMAT)

    # Rotating file logging
    try:
        settings.log_dir.mkdir(parents=True, exist_ok=True)
        logger.add(
            sink=settings.log_dir / file_name,
            level=settings.log_level,
            format=LOG_FORMAT,
            rotation=settings.log_max_bytes,
            retention=settings.log_backup_count,
            encoding=ENCODING,
            enqueue=True,
        )
    except OSError as exc:
        logger.warning(FILE_LOGGING_SETUP_ERROR_LOG_MESSAGE, settings.log_dir, exc)

    # Attach the intercept handler to the stdlib root logger
    logging.basicConfig(handlers=[InterceptHandler()], level=settings.log_level, force=True)

    # Let uvicorn's logs propagate so they go through Loguru too
    for name in ('uvicorn', 'uvicorn.access', 'uvicorn.error', 'fastapi'):
        std_logger = logging.getLogger(name)
        std_logger.handlers = []
        std_logger.propagate = True
