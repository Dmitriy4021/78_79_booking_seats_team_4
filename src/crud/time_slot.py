from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from crud.base import CRUDBase
from models.cafe import Cafe
from models.time_slot import TimeSlot
from schemas.time_slot import TimeSlotCreate


class CRUDTimeSlot(CRUDBase[TimeSlot]):
    """CRUD operations for the TimeSlot model."""

    async def get_by_cafe(
        self,
        cafe_id: int,
        session: AsyncSession,
        is_active: bool | None = None,
    ) -> list[TimeSlot]:
        """Get all time slots of a cafe."""
        query = (
            select(TimeSlot)
            .options(selectinload(TimeSlot.cafe))
            .where(TimeSlot.cafe_id == cafe_id)
        )

        if is_active is not None:
            query = query.where(TimeSlot.is_active == is_active)

        return list((await session.execute(query)).scalars().all())

    async def get_by_id_and_cafe(
        self,
        time_slot_id: int,
        cafe_id: int,
        session: AsyncSession,
        is_active: bool | None = True,
    ) -> TimeSlot | None:
        """Get a time slot by ID and cafe ID."""
        query = (
            select(TimeSlot)
            .options(selectinload(TimeSlot.cafe))
            .where(
                TimeSlot.id == time_slot_id,
                TimeSlot.cafe_id == cafe_id,
            )
        )
        if is_active is not None:
            query = query.where(TimeSlot.is_active == is_active)

        return (await session.execute(query)).scalars().first()

    async def create_for_cafe(
        self,
        cafe: Cafe,
        obj_in: TimeSlotCreate,
        session: AsyncSession,
    ) -> TimeSlot:
        """Create a time slot for a cafe."""
        time_slot = TimeSlot(
            **obj_in.model_dump(),
            cafe=cafe,
        )
        session.add(time_slot)
        await session.flush()
        return time_slot


time_slot_crud = CRUDTimeSlot(TimeSlot)
