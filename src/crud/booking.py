import datetime as dt
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload
from sqlalchemy.sql.elements import ColumnElement

from core.enums import BookingStatus
from crud.base import CRUDBase
from models.booking import Booking, BookingTableSlot
from models.cafe import cafe_managers
from models.table import Table
from models.time_slot import TimeSlot
from models.user import User
from schemas.booking import BookingCreate, BookingUpdate
from utils.common import utcnow

BOOKING_LOAD_OPTIONS = (
    joinedload(Booking.user),
    joinedload(Booking.cafe),
    selectinload(Booking.tables_slots.and_(BookingTableSlot.is_active.is_(True))).options(
        joinedload(BookingTableSlot.table),
        joinedload(BookingTableSlot.slot),
    ),
)


class CRUDBooking(CRUDBase[Booking]):
    """CRUD operations for the Booking model."""

    async def get_with_details(
        self,
        booking_id: int,
        session: AsyncSession,
    ) -> Booking | None:
        """Get a booking with related data and active table-slot pairs.

        Include inactive bookings and return None if the ID does not exist.
        Refresh loaded attributes and relationships to reflect database changes
        after waiting for a lock. Access checks belong to the service.
        """
        booking_query = (
            select(self.model)
            .where(self.model.id == booking_id)
            .options(*BOOKING_LOAD_OPTIONS)
            .execution_options(populate_existing=True)
        )
        return await session.scalar(booking_query)

    async def get_multi_with_details(
        self,
        session: AsyncSession,
        *,
        cafe_id: int | None = None,
        user_id: int | None = None,
        manager_id: int | None = None,
        is_active: bool | None = None,
    ) -> Sequence[Booking]:
        """Get booking details filtered by cafe, owner, manager and activity.

        Combine supplied filters; None leaves the corresponding filter unset.
        The manager filter selects bookings in cafes assigned to that manager,
        regardless of who owns the bookings. Return results ordered by ID.
        """
        bookings_query = select(self.model).options(*BOOKING_LOAD_OPTIONS).order_by(self.model.id)

        if cafe_id is not None:
            bookings_query = bookings_query.where(
                self.model.cafe_id == cafe_id,
            )

        if user_id is not None:
            bookings_query = bookings_query.where(
                self.model.user_id == user_id,
            )

        if manager_id is not None:
            managed_cafes_query = select(cafe_managers.c.cafe_id).where(
                cafe_managers.c.manager_id == manager_id,
            )
            bookings_query = bookings_query.where(
                self.model.cafe_id.in_(managed_cafes_query),
            )

        if is_active is not None:
            bookings_query = bookings_query.where(
                self.model.is_active.is_(is_active),
            )

        bookings = await session.scalars(bookings_query)
        return bookings.all()

    async def lock_booking_user(
        self,
        user_id: int,
        session: AsyncSession,
    ) -> None:
        """Lock the owner's user row to serialize booking writes for that user.

        The service acquires this lock before table locks and overlap checks,
        then reloads the booking when updating. The lock lasts until commit or rollback.
        This query does not validate whether the user exists.
        """
        user_query = select(User.id).where(User.id == user_id).with_for_update()
        await session.execute(user_query)

    async def lock_booking_tables(
        self,
        table_ids: tuple[int, ...],
        session: AsyncSession,
    ) -> None:
        """Lock tables in ID order after locking the booking owner.

        Both locks last until commit or rollback. The service checks overlaps
        after acquiring the locks in a READ COMMITTED transaction.
        """
        tables_query = select(Table.id).where(Table.id.in_(table_ids)).order_by(Table.id).with_for_update()
        await session.execute(tables_query)

    async def create_booking(
        self,
        booking_in: BookingCreate,
        user_id: int,
        session: AsyncSession,
        *,
        booking_status: BookingStatus,
    ) -> Booking:
        """Create a booking with its table-slot pairs without committing."""
        booking_data = booking_in.model_dump(exclude={'tables_slots'})
        table_slots = [
            BookingTableSlot(table_id=table_slot.table_id, slot_id=table_slot.slot_id)
            for table_slot in booking_in.tables_slots
        ]
        booking = self.model(
            **booking_data,
            user_id=user_id,
            status=booking_status,
            tables_slots=table_slots,
        )
        session.add(booking)
        await session.flush()
        return booking

    async def update_booking(
        self,
        booking: Booking,
        booking_in: BookingUpdate,
        session: AsyncSession,
    ) -> Booking:
        """Update supplied booking fields and table-slot pairs without committing.

        If pairs are supplied, deactivate omitted links, reactivate existing
        requested links and insert only new pairs. Leave pairs unchanged when
        omitted. The service handles access, business validation and locking.
        """
        booking_data = booking_in.model_dump(
            exclude={'tables_slots'},
            exclude_unset=True,
        )
        booking_fields = BookingUpdate(**booking_data)
        await super().update(booking, booking_fields, session)

        if booking_in.tables_slots is not None:
            links_query = select(BookingTableSlot).where(
                BookingTableSlot.booking_id == booking.id,
            )
            booking_links = (await session.scalars(links_query)).all()

            requested_pairs = {
                (table_slot.table_id, table_slot.slot_id) for table_slot in booking_in.tables_slots
            }
            existing_pairs = set()

            for booking_link in booking_links:
                pair = (booking_link.table_id, booking_link.slot_id)
                existing_pairs.add(pair)
                booking_link.is_active = pair in requested_pairs

            new_pairs = requested_pairs - existing_pairs
            session.add_all([
                BookingTableSlot(
                    booking_id=booking.id,
                    table_id=table_id,
                    slot_id=slot_id,
                )
                for table_id, slot_id in new_pairs
            ])

            booking.updated_at = utcnow()
            await session.flush()

        return booking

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
        """Check saved bookings for overlap on the requested date using EXISTS.

        Consider only active bookings and active links with a supplied booking
        status. Adjacent intervals do not overlap. Slots must stay within one day.
        Exclude the current booking by ID when checking an update. This query
        does not compare pairs within the incoming request.
        """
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
