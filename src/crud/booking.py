import datetime as dt

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement

from core.enums import BookingStatus
from crud.base import CRUDBase
from models.booking import Booking, BookingTableSlot
from models.time_slot import TimeSlot


class CRUDBooking(CRUDBase[Booking]):
    """CRUD operations for the Booking model."""

    @staticmethod
    async def _has_booking_overlap(
        overlap_condition: ColumnElement[bool],
        booking_date: dt.date,
        slot_start_time: dt.time,
        slot_end_time: dt.time,
        booking_statuses: tuple[BookingStatus, ...],
        session: AsyncSession,
        exclude_booking_id: int | None = None,
    ) -> bool:
        """Return whether a matching booking overlaps the selected time."""
        overlap_query = (
            select(Booking.id)
            .join(Booking.tables_slots)
            .join(BookingTableSlot.slot)
            .where(
                overlap_condition,
                Booking.booking_date == booking_date,
                Booking.is_active.is_(True),
                BookingTableSlot.is_active.is_(True),
                Booking.status.in_(booking_statuses),
                TimeSlot.start_time < slot_end_time,
                TimeSlot.end_time > slot_start_time,
            )
        )

        if exclude_booking_id is not None:
            overlap_query = overlap_query.where(
                Booking.id != exclude_booking_id,
            )

        overlap_exists = await session.scalar(select(overlap_query.exists()))
        return bool(overlap_exists)

    async def has_user_booking_overlap(
        self,
        user_id: int,
        booking_date: dt.date,
        slot_start_time: dt.time,
        slot_end_time: dt.time,
        booking_statuses: tuple[BookingStatus, ...],
        session: AsyncSession,
        exclude_booking_id: int | None = None,
    ) -> bool:
        """Return whether the user has an overlapping booking."""
        return await self._has_booking_overlap(
            overlap_condition=Booking.user_id == user_id,
            booking_date=booking_date,
            slot_start_time=slot_start_time,
            slot_end_time=slot_end_time,
            booking_statuses=booking_statuses,
            session=session,
            exclude_booking_id=exclude_booking_id,
        )

    async def has_table_booking_overlap(
        self,
        table_id: int,
        booking_date: dt.date,
        slot_start_time: dt.time,
        slot_end_time: dt.time,
        booking_statuses: tuple[BookingStatus, ...],
        session: AsyncSession,
        exclude_booking_id: int | None = None,
    ) -> bool:
        """Return whether the table has an overlapping booking."""
        return await self._has_booking_overlap(
            overlap_condition=BookingTableSlot.table_id == table_id,
            booking_date=booking_date,
            slot_start_time=slot_start_time,
            slot_end_time=slot_end_time,
            booking_statuses=booking_statuses,
            session=session,
            exclude_booking_id=exclude_booking_id,
        )


booking_crud = CRUDBooking(Booking)
