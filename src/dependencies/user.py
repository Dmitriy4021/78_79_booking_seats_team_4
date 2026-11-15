from typing import Annotated

from fastapi import Depends

from core.logging import set_log_user
from models.user import User


async def get_current_user() -> User:
    """Get current user (for FastAPI Depends).

    Also adds them to all log records.
    """
    user = User()  # TODO: bla bla bla somehow get the user with auth
    set_log_user(user.id, user.username)
    raise NotImplementedError


CurrentUser = Annotated[User, Depends(get_current_user)]
