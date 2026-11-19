from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from crud.base import CRUDBase
from models.user import User


class CRUDUser(CRUDBase[User]):
    """CRUD operations for the User model."""

    async def get_by_ids(
        self,
        user_ids: list[int],
        session: AsyncSession,
    ) -> list[User]:
        """Get users by their IDs."""
        query = select(self.model).where(self.model.id.in_(user_ids))
        return list((await session.execute(query)).scalars().all())


user_crud = CRUDUser(User)
