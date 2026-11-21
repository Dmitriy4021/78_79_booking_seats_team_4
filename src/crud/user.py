from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from crud.base import CRUDBase
from models.user import User


class CRUDUser(CRUDBase[User]):
    """CRUD operations for the User model."""

    async def get_by_email_or_phone(
        self, login: str, session: AsyncSession, is_active: bool | None = None
    ) -> User | None:
        """Get a user by email or phone."""
        column = self.model.email if '@' in login else self.model.phone
        query = select(self.model).where(column == login)

        if is_active is not None:
            query = query.where(self.model.is_active == is_active)

        return (await session.execute(query)).scalars().first()

    async def get_by_ids(
        self,
        user_ids: list[int],
        session: AsyncSession,
    ) -> list[User]:
        """Get users by their IDs."""
        query = select(self.model).where(self.model.id.in_(user_ids))
        return list((await session.execute(query)).scalars().all())


user_crud = CRUDUser(User)
