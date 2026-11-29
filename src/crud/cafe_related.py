from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from crud.base import CRUDBase
from models.cafe import Cafe
from models.table import Table
from models.time_slot import TimeSlot


class CRUDCafeRelated[ModelT: Table | TimeSlot, CreateT: BaseModel](CRUDBase[ModelT]):
    """CRUD operations for tables and time slots within a cafe."""

    async def get_by_cafe(
        self,
        cafe_id: int,
        session: AsyncSession,
        is_active: bool | None = None,
    ) -> list[ModelT]:
        """List items in a cafe with the cafe relationship loaded."""
        query = select(self.model).options(selectinload(self.model.cafe)).where(self.model.cafe_id == cafe_id)

        if is_active is not None:
            query = query.where(self.model.is_active == is_active)

        return list((await session.execute(query)).scalars().all())

    async def get_by_id_and_cafe(
        self,
        obj_id: int,
        cafe_id: int,
        session: AsyncSession,
        is_active: bool | None = True,
    ) -> ModelT | None:
        """Get an item by ID within its cafe, with the cafe relationship loaded."""
        query = (
            select(self.model)
            .options(selectinload(self.model.cafe))
            .where(self.model.id == obj_id, self.model.cafe_id == cafe_id)
        )
        if is_active is not None:
            query = query.where(self.model.is_active == is_active)

        return (await session.execute(query)).scalars().first()

    async def create_for_cafe(self, cafe: Cafe, obj_in: CreateT, session: AsyncSession) -> ModelT:
        """Create an item linked to a cafe and flush it to the database."""
        db_obj = self.model(**obj_in.model_dump(), cafe=cafe)
        session.add(db_obj)
        await session.flush()
        return db_obj
