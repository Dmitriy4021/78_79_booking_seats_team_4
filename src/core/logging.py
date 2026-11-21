"""Centralized logging: all records (ours and stdlib's) go through loguru to the console and a rotated file.

Records are credited to ``SYSTEM`` unless a user is set: ``RequestLoggingMiddleware`` opens
a ``log_context()`` per request and ``CurrentUser`` fills in the user with ``set_log_user()``.
"""

import inspect
import logging
import sys
from collections.abc import Generator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from loguru import logger

from core.constants import ENCODING, LOG_FILE_NAME, SYSTEM_USERNAME, SYSTEM_USER_ID
from core.settings import settings

if TYPE_CHECKING:
    from loguru import Record

__all__ = [
    'InterceptHandler',
    'LogUser',
    'configure_loguru',
    'log_context',
    'set_log_user',
]

FILE_FORMAT = (
    '{time:YYYY-MM-DD HH:mm:ss.SSS Z} '
    '| {level: <8} '
    '| {extra[username]} (id={extra[user_id]}) '
    '| {name} | {message}'
)
CONSOLE_FORMAT = (
    '<green>{time:YYYY-MM-DD HH:mm:ss.SSS Z}</green> '
    '| <level>{level: <8}</level> '
    '| <cyan>{extra[username]}</cyan> (id={extra[user_id]}) '
    '| <dim>{name}</dim> '
    '| <level>{message}</level>'
)

LOG_FILE_UNAVAILABLE_LOG_MESSAGE = 'Logging to a file is unavailable, log directory {} is unusable: {}'
LOGGING_CONFIGURED_LOG_MESSAGE = 'Logging configured: level={level}, file={file}'

NO_LOG_FILE = 'none (console only)'


_REROUTED_STDLIB_LOGGERS = (
    # These are re-routed into loguru.
    'uvicorn',
    'uvicorn.error',
    'uvicorn.access',
)

_DISABLED_STDLIB_LOGGERS = (
    'uvicorn.access',  # replaced by ``RequestLoggingMiddleware``.
)


@dataclass
class LogUser:
    """The user to whom log records of the current context are credited."""

    user_id: int | str = SYSTEM_USER_ID
    username: str = SYSTEM_USERNAME


_log_user_var: ContextVar[LogUser | None] = ContextVar('log_user', default=None)


@contextmanager
def log_context(
    user_id: int | str = SYSTEM_USER_ID,
    username: str = SYSTEM_USERNAME,
) -> Generator[LogUser]:
    """Credit all log records made inside the block to a user (``SYSTEM`` by default)."""
    holder = LogUser(user_id=user_id, username=username)
    token = _log_user_var.set(holder)
    try:
        yield holder
    finally:
        _log_user_var.reset(token)


def set_log_user(user_id: int | str, username: str) -> None:
    """Credit the rest of the current log context to this user (mutates the holder in place)."""
    holder = _log_user_var.get()
    if holder is None:
        _log_user_var.set(LogUser(user_id=user_id, username=username))
        return
    holder.user_id = user_id
    holder.username = username


def _patch_record(record: 'Record') -> None:
    """Put ``username`` and ``user_id`` into every record."""
    holder = _log_user_var.get()
    record['extra'].setdefault('username', holder.username if holder else SYSTEM_USERNAME)
    record['extra'].setdefault('user_id', holder.user_id if holder else SYSTEM_USER_ID)


class InterceptHandler(logging.Handler):
    """Forward standard-library ``logging`` records (uvicorn, FastAPI, ...) to loguru."""

    def emit(self, record: logging.LogRecord) -> None:
        """Re-emit the record through loguru."""
        # Get corresponding Loguru level if it exists.
        level: str | int
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        # Find caller from where originated the logged message (so that ``{name}`` is not "logging").
        frame, depth = inspect.currentframe(), 0
        while frame and (depth == 0 or frame.f_code.co_filename == logging.__file__):
            frame = frame.f_back
            depth += 1

        logger.opt(depth=depth, exception=record.exc_info).log(level, record.getMessage())


def _intercept_stdlib_logging() -> None:
    """Route standard-library logging into loguru."""
    root = logging.getLogger()
    root.handlers = [InterceptHandler()]
    root.setLevel(settings.log_level)

    for name in _REROUTED_STDLIB_LOGGERS:
        std_logger = logging.getLogger(name)
        std_logger.handlers = []
        std_logger.propagate = True
    for name in _DISABLED_STDLIB_LOGGERS:
        logging.getLogger(name).disabled = True


def _add_file_sink() -> Path | None:
    """Add the rotated log file as a loguru sink; return its path, or ``None`` if it's unavailable."""
    log_file_path = settings.log_dir / LOG_FILE_NAME
    try:
        settings.log_dir.mkdir(parents=True, exist_ok=True)
        logger.add(
            sink=log_file_path,
            level=settings.log_level,
            format=FILE_FORMAT,
            rotation=settings.log_max_bytes,  # size in bytes
            retention=settings.log_backup_count,  # number of files to keep
            encoding=ENCODING,
            enqueue=True,  # don't block the event loop on disk I/O
            backtrace=True,
            diagnose=False,  # never dump variable values (might be sensitive) into logs
        )
    except OSError as exc:
        logger.error(LOG_FILE_UNAVAILABLE_LOG_MESSAGE, settings.log_dir, exc)
        return None
    return log_file_path


def _add_console_sink() -> None:
    """Add the console log as a loguru sink."""
    logger.add(
        sink=sys.stderr,
        level=settings.log_level,
        format=CONSOLE_FORMAT,
        colorize=True,
        backtrace=True,
        diagnose=False,
    )


def configure_loguru() -> None:
    """Set up logging for the whole application."""
    logger.remove()
    logger.configure(patcher=_patch_record)
    _add_console_sink()
    log_file_path = _add_file_sink()
    _intercept_stdlib_logging()
    logger.info(LOGGING_CONFIGURED_LOG_MESSAGE, level=settings.log_level, file=log_file_path or NO_LOG_FILE)
