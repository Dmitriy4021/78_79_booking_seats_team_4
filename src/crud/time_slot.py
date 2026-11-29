from datetime import time

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from crud.cafe_related import CRUDCafeRelated
from models.time_slot import TimeSlot
from schemas.time_slot import TimeSlotCreate


class CRUDTimeSlot(CRUDCafeRelated[TimeSlot, TimeSlotCreate]):
    """CRUD operations for the TimeSlot model."""

    async def get_duplicate(
        self,
        cafe_id: int,
        start_time: time,
        session: AsyncSession,
        exclude_id: int | None = None,
    ) -> bool:
        """Return whether the cafe already has an active slot with the same start time."""
        query = select(TimeSlot.id).where(
            TimeSlot.cafe_id == cafe_id,
            TimeSlot.start_time == start_time,
            TimeSlot.is_active.is_(True),
        )
        if exclude_id is not None:
            query = query.where(TimeSlot.id != exclude_id)

        return bool(await session.scalar(select(query.exists())))


time_slot_crud = CRUDTimeSlot(TimeSlot)
