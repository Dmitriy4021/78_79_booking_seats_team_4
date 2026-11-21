"""Centralized logging.

Every log record (ours, uvicorn's, SQLAlchemy's, ...) goes through ``loguru`` into two sinks (per spec):

* the console;
* a size-rotated file.

Each record provides (per spec):

* Date and time of the record.
* The logging level.
* The user (username, id) on whose behalf it was made. If a record was made not on behalf of any user then
  it's logged as ``SYSTEM (id=-)``.
* The event's description.

An example of a log line:

.. code-block:: log

    2026-11-14 12:00:00.123 +00:00 | 💬 INFO     | alice (id=7) | crud.base | Created record in table "cafes"
    2026-11-14 18:54:19.978 +00:00 | 💬 INFO     | SYSTEM (id=-) | main | GET / -> 200 (3 ms)
    2026-11-14 18:55:02.410 +00:00 | ❌ ERROR    | SYSTEM (id=-) | main | GET /error -> 500 (18 ms)


How the user gets into a record
-------------------------------
it's a bit convoluted so here is some explanation:

* For every HTTP request ``RequestLoggingMiddleware`` opens a ``log_context()`` that sets everything to be
  credited to ``SYSTEM`` until user is set;
* The authentication dependency ``CurrentUser`` calls ``set_log_user()`` once the user is known;
* from then on, *every* record made while serving that request carries the user data.

Any other code in the repository (e.g background tasks) can do the same with
``with log_context(user_id, username):``.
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

LEVEL_ICONS = {
    'TRACE': '🔍',
    'DEBUG': '🐛',
    'INFO': '💬',
    'SUCCESS': '✅',
    'WARNING': '🔶',
    'ERROR': '❌',
    'CRITICAL': '💀',
}

ICON_FORMAT = '{level.icon} '

FILE_FORMAT = (
    '{time:YYYY-MM-DD HH:mm:ss.SSS Z} '
    f'| {ICON_FORMAT}{{level: <8}} '
    '| {extra[username]} (id={extra[user_id]}) '
    '| {name} | {message}'
)
CONSOLE_FORMAT = (
    '<green>{time:YYYY-MM-DD HH:mm:ss.SSS Z}</green> '
    f'| {ICON_FORMAT}<level>{{level: <8}}</level> '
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
    """The user to whom log records of the current context are credited.

    Parameters
    ----------
    user_id
        ID of the user (``-`` for the system).
    username
        Name of the user (``SYSTEM`` for the system).
    """

    user_id: int | str = SYSTEM_USER_ID
    username: str = SYSTEM_USERNAME


_log_user_var: ContextVar[LogUser | None] = ContextVar('log_user', default=None)


@contextmanager
def log_context(
    user_id: int | str = SYSTEM_USER_ID,
    username: str = SYSTEM_USERNAME,
) -> Generator[LogUser]:
    """Credit all log records made inside the ``with log_context`` block to a user.

    Initially, the user is considered ``SYSTEM``.
    Then ``set_log_user`` method (defined below) sets it later somewhere.

    Parameters
    ----------
    user_id
        ID of the user the records are credited to.
    username
        Name of the user.

    Yields
    ------
    LogUser
        The dataclass of the current user. It's mutable by design.
    """
    holder = LogUser(user_id=user_id, username=username)
    token = _log_user_var.set(holder)
    try:
        yield holder
    finally:
        _log_user_var.reset(token)


def set_log_user(user_id: int | str, username: str) -> None:
    """Credit the rest of the current log context to this user.

    This method is supposed to be called right after the user is authenticated,
    e.g. in ``CurrentUser`` dependency. The holder is mutated/changed *in place*.

    If there is currently no open context var then a new one is started.

    Parameters
    ----------
    user_id
        ID of the authenticated user.
    username
        Name of the authenticated user.
    """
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
    """Forward standard-library ``logging`` records to loguru.

    This is the recipe from the `loguru documentation
    <https://loguru.readthedocs.io/en/stable/overview.html#entirely-compatible-with-standard-logging>`_.

    Internally, uvicorn and FastAPI utilize standard logging module, so we have to do some extra setup
    to intercept it. And it formats them in the same style as our application's own logs.
    """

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
    """Add the rotated log file as a loguru sink.

    Returns
    -------
    Path | None
        Path of the log file, or ``None`` if the file could not be setup.
    """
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


def _set_level_icons() -> None:
    """Set the icons of the log levels (see ``LEVEL_ICONS``)."""
    for level, icon in LEVEL_ICONS.items():
        logger.level(level, icon=icon)


def _console_supports_icons() -> bool:
    """Whether the console can print emoji."""
    return (sys.stderr.encoding or '').lower().replace('-', '').startswith('utf')


def _add_console_sink() -> None:
    """Add the console log as a loguru sink."""
    console_format = CONSOLE_FORMAT if _console_supports_icons() else CONSOLE_FORMAT.replace(ICON_FORMAT, '')
    logger.add(
        sink=sys.stderr,
        level=settings.log_level,
        format=console_format,
        colorize=True,
        backtrace=True,
        diagnose=False,
    )


def configure_loguru() -> None:
    """Set up logging for the whole application."""
    logger.remove()
    logger.configure(patcher=_patch_record)
    _set_level_icons()
    _add_console_sink()
    log_file_path = _add_file_sink()
    _intercept_stdlib_logging()
    logger.info(LOGGING_CONFIGURED_LOG_MESSAGE, level=settings.log_level, file=log_file_path or NO_LOG_FILE)
