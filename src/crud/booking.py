import datetime as dt
from collections.abc import Sequence

from sqlalchemy import DateTime, Interval, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload
from sqlalchemy.sql.elements import ColumnElement

from core.constants import BOOKING_TIMEZONE, BOOKING_TIMEZONE_NAME, REMINDER_DISABLED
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
        status: BookingStatus | None = None,
        booking_date_until: dt.date | None = None,
    ) -> Sequence[Booking]:
        """Get booking details filtered by cafe, owner, manager, activity, status and date.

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

        if status is not None:
            bookings_query = bookings_query.where(
                self.model.status == status,
            )

        if booking_date_until is not None:
            bookings_query = bookings_query.where(
                self.model.booking_date <= booking_date_until,
            )

        bookings = await session.scalars(bookings_query)
        return bookings.all()

    async def get_due_reminder_ids(
        self,
        session: AsyncSession,
        *,
        now: dt.datetime,
        date_from: dt.date,
        date_to: dt.date,
        limit: int,
    ) -> list[int]:
        """IDs of pending bookings with ``start - remind_before_minutes <= now < start`` (soonest first)."""
        start_at = func.timezone(
            BOOKING_TIMEZONE_NAME,
            Booking.booking_date + func.min(TimeSlot.start_time),
            type_=DateTime(timezone=True),
        )
        lead_time = func.make_interval(0, 0, 0, 0, 0, Booking.remind_before_minutes, type_=Interval)
        statement = (
            select(Booking.id)
            .join(target=BookingTableSlot, onclause=BookingTableSlot.booking_id == Booking.id)
            .join(target=TimeSlot, onclause=TimeSlot.id == BookingTableSlot.slot_id)
            .join(target=User, onclause=User.id == Booking.user_id)
            .where(
                Booking.is_active.is_(True),
                Booking.status == BookingStatus.BOOKING,
                Booking.remind_before_minutes > 0,
                Booking.reminder_sent_at.is_(other=None),
                Booking.booking_date.between(cleft=date_from, cright=date_to),
                BookingTableSlot.is_active.is_(other=True),
                User.is_active.is_(other=True),
                User.email.is_not(other=None),
            )
            .group_by(Booking.id, Booking.booking_date, Booking.remind_before_minutes)
            .having(start_at - lead_time <= now, start_at > now)
            .order_by(start_at, Booking.id)
            .limit(limit)
        )
        return list(await session.scalars(statement))

    async def claim_reminder(
        self,
        booking_id: int,
        claimed_at: dt.datetime,
        session: AsyncSession,
    ) -> bool:
        """Mark the reminder of a booking as sent, so only one celery worker sends it."""
        statement = (
            update(table=Booking)
            .where(
                Booking.id == booking_id,
                Booking.is_active.is_(other=True),
                Booking.status == BookingStatus.BOOKING,
                Booking.remind_before_minutes > REMINDER_DISABLED,
                Booking.reminder_sent_at.is_(other=None),
            )
            .values(reminder_sent_at=claimed_at, updated_at=Booking.updated_at)
            .returning(Booking.id)
        )
        claimed_id = await session.scalar(statement)
        return claimed_id is not None

    async def release_reminder(
        self,
        booking_id: int,
        session: AsyncSession,
    ) -> None:
        """Make a claimed reminder pending again (e.g. for failures)."""
        release_statement = (
            update(table=Booking)
            .where(Booking.id == booking_id)
            .values(reminder_sent_at=None, updated_at=Booking.updated_at)
        )
        await session.execute(release_statement)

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

    async def has_active_bookings(
        self,
        session: AsyncSession,
        user_id: int | None = None,
        cafe_id: int | None = None,
    ) -> bool:
        """Check for an active booking with status ACTIVE today or later."""
        today = dt.datetime.now(BOOKING_TIMEZONE).date()
        scope = Booking.user_id == user_id if user_id is not None else Booking.cafe_id == cafe_id
        active_bookings = select(Booking.id).where(
            scope,
            Booking.is_active.is_(True),
            Booking.status == BookingStatus.ACTIVE,
            Booking.booking_date >= today,
        )
        return bool(await session.scalar(select(active_bookings.exists())))

    async def has_bookings_for_slot(
        self, time_slot_id: int, booking_statuses: tuple[BookingStatus, ...], session: AsyncSession
    ) -> bool:
        """Check for active bookings linked to the slot today or later."""
        today = dt.datetime.now(BOOKING_TIMEZONE).date()
        bookings = (
            select(Booking.id)
            .join(Booking.tables_slots)
            .where(
                BookingTableSlot.slot_id == time_slot_id,
                BookingTableSlot.is_active.is_(True),
                Booking.is_active.is_(True),
                Booking.status.in_(booking_statuses),
                Booking.booking_date >= today,
            )
        )
        return bool(await session.scalar(select(bookings.exists())))

    async def cancel_future_bookings(
        self,
        session: AsyncSession,
        user_id: int | None = None,
        cafe_id: int | None = None,
        *,
        now: dt.datetime,
    ) -> list[int]:
        """Cancel unstarted BOOKING records for the user or cafe and return their IDs."""
        scope = Booking.user_id == user_id if user_id is not None else Booking.cafe_id == cafe_id
        first_slot_start = (
            select(func.min(TimeSlot.start_time))
            .select_from(BookingTableSlot)
            .join(BookingTableSlot.slot)
            .where(BookingTableSlot.booking_id == Booking.id, BookingTableSlot.is_active.is_(True))
            .correlate(Booking)
            .scalar_subquery()
        )
        start_at = func.timezone(
            BOOKING_TIMEZONE_NAME,
            Booking.booking_date + first_slot_start,
            type_=DateTime(timezone=True),
        )
        statement = (
            update(Booking)
            .where(
                scope,
                Booking.is_active.is_(True),
                Booking.status == BookingStatus.BOOKING,
                Booking.booking_date >= now.date(),
                start_at > now,
            )
            .values(status=BookingStatus.CANCELED, updated_at=utcnow())
            .returning(Booking.id)
        )
        return list(await session.scalars(statement))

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

        if booking_data.get('booking_date', booking.booking_date) != booking.booking_date:
            booking.reminder_sent_at = None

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
            previous_slot_ids = set()

            for booking_link in booking_links:
                pair = (booking_link.table_id, booking_link.slot_id)
                existing_pairs.add(pair)
                if booking_link.is_active:
                    previous_slot_ids.add(booking_link.slot_id)
                booking_link.is_active = pair in requested_pairs

            requested_slot_ids = {slot_id for _, slot_id in requested_pairs}
            if requested_slot_ids != previous_slot_ids and (
                await self._first_slot_start(previous_slot_ids, session)
                != await self._first_slot_start(requested_slot_ids, session)
            ):
                booking.reminder_sent_at = None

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
    async def _first_slot_start(slot_ids: set[int], session: AsyncSession) -> dt.time | None:
        """Get the earliest start time among the given time slots."""
        if not slot_ids:
            return None
        return await session.scalar(select(func.min(TimeSlot.start_time)).where(TimeSlot.id.in_(slot_ids)))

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
