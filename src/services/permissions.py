from sqlalchemy.ext.asyncio import AsyncSession

from core.enums import UserRole
from crud.cafe import cafe_crud
from exceptions import ForbiddenError
from models.user import User


async def check_cafe_manager(
    cafe_id: int,
    current_user: User,
    session: AsyncSession,
) -> None:
    """Check whether the manager is assigned to the cafe."""
    if current_user.role != UserRole.MANAGER:
        return

    is_manager = await cafe_crud.is_cafe_manager(
        cafe_id=cafe_id,
        manager_id=current_user.id,
        session=session,
    )

    if not is_manager:
        raise ForbiddenError('You are not a manager of this cafe.')
