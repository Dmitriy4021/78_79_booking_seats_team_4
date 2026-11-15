from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from crud.base import CRUDBase
from models.cafe import Cafe, cafe_managers


class CRUDCafe(CRUDBase[Cafe]):
    """CRUD operations for the Cafe model."""

    async def is_cafe_manager(
        self,
        cafe_id: int,
        manager_id: int,
        session: AsyncSession,
    ) -> bool:
        """Return whether the manager is linked to the cafe.

        Check only the association; user roles and access rules are handled
        by the service.
        """
        manager_query = select(cafe_managers.c.manager_id).where(
            cafe_managers.c.cafe_id == cafe_id,
            cafe_managers.c.manager_id == manager_id,
        )
        manager_exists = await session.scalar(select(manager_query.exists()))
        return bool(manager_exists)


cafe_crud = CRUDCafe(Cafe)
