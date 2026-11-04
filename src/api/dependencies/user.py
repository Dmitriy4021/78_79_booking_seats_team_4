from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends

from models.user import User

from core.logging import user_log_context


async def get_current_user() -> User:
    """Get current user (for FastAPI Depends)."""
    raise NotImplementedError


CurrentUser = Annotated[User, Depends(get_current_user)]


async def get_current_user_with_logging(
    user: CurrentUser,
) -> AsyncGenerator[User, None]:
    """Get the authenticated user and add them to all log records of the request (for FastAPI Depends)."""
    with user_log_context(user.username, user.id):
        yield user  # ruff: ignore[ASYNC119]


# ``CurrentLoggingUser`` should be used over ``CurrentUser`` in requests and services
# in order to include user data into logs.
CurrentLoggingUser = Annotated[User, Depends(get_current_user_with_logging)]
