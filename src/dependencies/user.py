from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from core.enums import UserRole
from core.logging import set_log_user
from core.security import decode_token
from crud.user import user_crud
from dependencies.db import SessionDep
from exceptions import ForbiddenError, UnauthorizedError
from models.user import User

bearer_schema = HTTPBearer(bearerFormat='JWT', auto_error=False)


async def get_current_user(
    session: SessionDep, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_schema)]
) -> User:
    """Get current user (for FastAPI Depends).

    Also adds them to all log records.
    """
    if credentials is None:
        raise UnauthorizedError

    token_data = decode_token(credentials.credentials)
    if not token_data:
        raise UnauthorizedError

    subject = token_data.get('sub')
    if subject is None:
        raise UnauthorizedError

    user_id = int(subject)

    user = await user_crud.get(obj_id=user_id, session=session, is_active=True)
    if not user:
        raise UnauthorizedError

    set_log_user(user.id, user.username)
    return user


async def is_staff(user: User = Depends(get_current_user)) -> User:
    """Check if User has staff status."""
    if user.role in (UserRole.MANAGER, UserRole.ADMIN):
        return user
    raise ForbiddenError


CurrentUser = Annotated[User, Depends(get_current_user)]
CurrentStaffUser = Annotated[User, Depends(is_staff)]
