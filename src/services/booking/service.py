import datetime as dt

from loguru import logger
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from core.constants import BOOKING_TIMEZONE
from core.enums import BookingStatus, UserRole
from crud.booking import booking_crud
from crud.cafe import cafe_crud
from crud.table import table_crud
from crud.time_slot import time_slot_crud
from exceptions import BadRequestError, ConflictError, NotFoundError, UnprocessableError
from models.booking import Booking
from models.user import User
from schemas.booking import BookingCreate, BookingInfo, BookingTableSlot, BookingUpdate
from services.booking.validators import (
    BOOKING_CONFLICT_STATUSES,
    validate_booking_access,
    validate_booking_capacity,
    validate_booking_resource_cafe,
    validate_booking_start_time,
    validate_booking_update_status,
    validate_booking_update_time,
    validate_table_booking_overlap,
    validate_user_booking_overlap,
)
from services.notifications.changes import BookingSnapshot
from services.notifications.dispatcher import notify_booking_changed, notify_booking_created
from services.validators import get_object_or_error

BOOKING_CANCELLATION_SCOPE_ERROR = 'Provide exactly one of user_id or cafe_id.'
BOOKING_NOT_FOUND_ERROR = 'Booking not found.'
TABLE_RESOURCE_NAME = 'Table'
TIME_SLOT_RESOURCE_NAME = 'Time slot'
BOOKING_CREATED_LOG_MESSAGE = 'Booking created: id={}'
BOOKING_UPDATED_LOG_MESSAGE = 'Booking updated: id={}'
BOOKING_CREATE_FAILED_LOG_MESSAGE = 'Database error while creating a booking.'
BOOKING_UPDATE_FAILED_LOG_MESSAGE = 'Database error while updating booking: id={}'
BOOKING_CREATE_ERROR = 'Failed to create the booking.'
BOOKING_UPDATE_ERROR = 'Failed to update the booking.'
ACTIVE_BOOKINGS_CONFLICT = 'Deactivation is blocked while there are active bookings.'


class BookingService:
    """Create, retrieve and update bookings using the request's database session."""

    def __init__(self, session: AsyncSession) -> None:
        self._session: AsyncSession = session
        self._crud = booking_crud

    async def cancel_future_bookings(
        self, *, user_id: int | None = None, cafe_id: int | None = None
    ) -> list[int]:
        """Cancel future bookings for a user or cafe.

        Pass exactly one of user_id or cafe_id.
        Raise ConflictError if active bookings exist.
        """
        if (user_id is None) == (cafe_id is None):
            raise ValueError(BOOKING_CANCELLATION_SCOPE_ERROR)

        if await self._crud.has_active_bookings(self._session, user_id=user_id, cafe_id=cafe_id):
            raise ConflictError(ACTIVE_BOOKINGS_CONFLICT)

        return await self._crud.cancel_future_bookings(
            self._session, user_id=user_id, cafe_id=cafe_id, now=dt.datetime.now(BOOKING_TIMEZONE)
        )

    async def _get_booking_with_access(
        self,
        booking_id: int,
        current_user: User,
    ) -> tuple[Booking, bool]:
        """Load a booking, check access and return its staff access flag.

        Raise NotFoundError for a missing booking or ForbiddenError for denied
        access. A False flag means owner access with client restrictions.
        """
        booking = await self._crud.get_with_details(
            booking_id=booking_id,
            session=self._session,
        )
        if booking is None:
            raise NotFoundError(BOOKING_NOT_FOUND_ERROR)

        has_staff_access = await validate_booking_access(
            booking,
            current_user,
            session=self._session,
        )

        return booking, has_staff_access

    async def _validate_booking_selection(
        self,
        cafe_id: int,
        booking_date: dt.date,
        tables_slots: list[BookingTableSlot],
        user_id: int,
        *,
        check_start_time: bool = True,
        check_overlaps: bool = True,
        exclude_booking_id: int | None = None,
    ) -> None:
        """Check resource availability, cafe membership and optional time rules.

        Always require an active cafe, table and slot for each selected pair.
        check_start_time rejects starts in the past; check_overlaps checks saved
        bookings for conflicts with the owner and selected table. user_id identifies
        the booking owner. exclude_booking_id omits the current booking from conflict
        checks. Overlap checks run with owner and table locks held by the caller.
        """
        await get_object_or_error(
            session=self._session,
            crud=cafe_crud,
            obj_id=cafe_id,
            error_type=BadRequestError,
        )

        for table_slot in tables_slots:
            table = await get_object_or_error(
                session=self._session,
                crud=table_crud,
                obj_id=table_slot.table_id,
                error_type=BadRequestError,
            )
            slot = await get_object_or_error(
                session=self._session,
                crud=time_slot_crud,
                obj_id=table_slot.slot_id,
                error_type=BadRequestError,
            )
            validate_booking_resource_cafe(table, cafe_id, TABLE_RESOURCE_NAME)
            validate_booking_resource_cafe(slot, cafe_id, TIME_SLOT_RESOURCE_NAME)

            if check_start_time:
                booking_start = dt.datetime.combine(
                    booking_date,
                    slot.start_time,
                    tzinfo=BOOKING_TIMEZONE,
                )
                current_datetime = dt.datetime.now(BOOKING_TIMEZONE)
                validate_booking_start_time(booking_start, current_datetime)

            if check_overlaps:
                await validate_user_booking_overlap(
                    user_id=user_id,
                    booking_date=booking_date,
                    slot=slot,
                    session=self._session,
                    exclude_booking_id=exclude_booking_id,
                )
                await validate_table_booking_overlap(
                    table_id=table.id,
                    booking_date=booking_date,
                    slot=slot,
                    session=self._session,
                    exclude_booking_id=exclude_booking_id,
                )

    async def create_booking(
        self,
        booking_in: BookingCreate,
        current_user: User,
    ) -> BookingInfo:
        """Create a BOOKING record owned by the authenticated user.

        Lock the owner and selected tables before validation. Build the response
        before committing and roll back if validation or persistence fails.
        Log success only after the transaction commits.
        Database failures are logged and raised as UnprocessableError.
        """
        try:
            table_ids = tuple({table_slot.table_id for table_slot in booking_in.tables_slots})
            await self._crud.lock_booking_user(
                user_id=current_user.id,
                session=self._session,
            )
            table_capacities = await self._crud.lock_booking_tables(
                table_ids=table_ids, session=self._session
            )

            await self._validate_booking_selection(
                cafe_id=booking_in.cafe_id,
                booking_date=booking_in.booking_date,
                tables_slots=booking_in.tables_slots,
                user_id=current_user.id,
            )

            validate_booking_capacity(
                guest_number=booking_in.guest_number,
                table_ids={item.table_id for item in booking_in.tables_slots},
                table_capacities=table_capacities,
            )

            booking = await self._crud.create_booking(
                booking_in=booking_in,
                user_id=current_user.id,
                session=self._session,
                booking_status=BookingStatus.BOOKING,
            )
            booking_with_details = await self._crud.get_with_details(
                booking_id=booking.id,
                session=self._session,
            )
            booking_info = BookingInfo.model_validate(booking_with_details)

            await self._session.commit()
        except SQLAlchemyError as database_error:
            await self._session.rollback()
            logger.exception(BOOKING_CREATE_FAILED_LOG_MESSAGE)
            raise UnprocessableError(BOOKING_CREATE_ERROR) from database_error
        except Exception:
            await self._session.rollback()
            raise

        booking_id = booking_info.id
        logger.info(BOOKING_CREATED_LOG_MESSAGE, booking_id)
        await notify_booking_created(booking_id=booking_id, actor=current_user)

        return booking_info

    def _validate_booking_update(
        self,
        booking: Booking,
        booking_in: BookingUpdate,
        has_staff_access: bool,
    ) -> None:
        """Check update permissions against the existing status and start time.

        Status and time validators apply client restrictions using the staff
        access flag. The start is calculated from the existing date and earliest
        slot, before applying the requested changes.
        """
        validate_booking_update_status(
            booking,
            has_staff_access=has_staff_access,
            requested_status=booking_in.status,
        )

        first_slot_start = min(booking_link.slot.start_time for booking_link in booking.tables_slots)
        booking_start = dt.datetime.combine(
            booking.booking_date,
            first_slot_start,
            tzinfo=BOOKING_TIMEZONE,
        )
        current_datetime = dt.datetime.now(BOOKING_TIMEZONE)
        validate_booking_update_time(
            booking_start,
            current_datetime,
            has_staff_access=has_staff_access,
        )

    async def update_booking(
        self,
        booking_id: int,
        booking_in: BookingUpdate,
        current_user: User,
    ) -> BookingInfo:
        """Validate and save a partial booking update in one transaction.

        Reload the booking after locking its owner, then lock existing and
        requested tables. Apply client time restrictions to the original start.
        Recheck the selection when the date or pairs change, or the booking starts
        occupying tables again. Check conflicts only if the final state occupies
        tables. Commit the update or roll back on failure, preserving omitted fields.
        Database failures are logged and raised as UnprocessableError.
        """
        try:
            booking, _ = await self._get_booking_with_access(
                booking_id=booking_id,
                current_user=current_user,
            )
            await self._crud.lock_booking_user(
                user_id=booking.user_id,
                session=self._session,
            )

            booking, has_staff_access = await self._get_booking_with_access(
                booking_id=booking_id,
                current_user=current_user,
            )

            existing_tables_slots = [
                BookingTableSlot(
                    table_id=booking_link.table_id,
                    slot_id=booking_link.slot_id,
                )
                for booking_link in booking.tables_slots
            ]
            tables_slots = (
                booking_in.tables_slots if booking_in.tables_slots is not None else existing_tables_slots
            )
            existing_pairs = {
                (table_slot.table_id, table_slot.slot_id) for table_slot in existing_tables_slots
            }
            requested_pairs = {(table_slot.table_id, table_slot.slot_id) for table_slot in tables_slots}
            table_ids = tuple({table_slot.table_id for table_slot in (*existing_tables_slots, *tables_slots)})
            table_capacities = await self._crud.lock_booking_tables(
                table_ids=table_ids, session=self._session
            )

            self._validate_booking_update(
                booking=booking,
                booking_in=booking_in,
                has_staff_access=has_staff_access,
            )

            booking_changes = booking_in.model_dump(
                exclude={'tables_slots'},
                exclude_unset=True,
            )
            guest_number = booking_changes.get('guest_number', booking.guest_number)
            selected_table_ids = {item.table_id for item in tables_slots}
            existing_table_ids = {item.table_id for item in existing_tables_slots}
            capacity_changed = (
                guest_number != booking.guest_number or selected_table_ids != existing_table_ids
            )
            booking_date = booking_changes.get('booking_date', booking.booking_date)
            booking_status = booking_changes.get('status', booking.status)
            booking_is_active = booking_changes.get('is_active', booking.is_active)

            schedule_changed = booking_date != booking.booking_date or {
                slot_id for _, slot_id in existing_pairs
            } != {slot_id for _, slot_id in requested_pairs}
            selection_changed = booking_date != booking.booking_date or requested_pairs != existing_pairs
            occupies_tables = booking_is_active and booking_status in BOOKING_CONFLICT_STATUSES
            was_occupying_tables = booking.is_active and booking.status in BOOKING_CONFLICT_STATUSES

            # Recheck changed selections and restored bookings, since released tables may now be occupied.
            if selection_changed or (occupies_tables and not was_occupying_tables):
                await self._validate_booking_selection(
                    cafe_id=booking.cafe_id,
                    booking_date=booking_date,
                    tables_slots=tables_slots,
                    user_id=booking.user_id,
                    check_start_time=schedule_changed or not has_staff_access,
                    check_overlaps=occupies_tables,
                    exclude_booking_id=booking.id,
                )
            if occupies_tables and (capacity_changed or not was_occupying_tables):
                validate_booking_capacity(
                    guest_number=guest_number, table_ids=selected_table_ids, table_capacities=table_capacities
                )
            snapshot_before = BookingSnapshot.from_booking(booking)
            await self._crud.update_booking(
                booking=booking,
                booking_in=booking_in,
                session=self._session,
            )
            booking_with_details = await self._crud.get_with_details(
                booking_id=booking.id,
                session=self._session,
            )
            if booking_with_details is None:
                raise UnprocessableError(BOOKING_UPDATE_ERROR)
            booking_info = BookingInfo.model_validate(booking_with_details)
            snapshot_after = BookingSnapshot.from_booking(booking_with_details)

            await self._session.commit()
        except SQLAlchemyError as database_error:
            await self._session.rollback()
            logger.exception(BOOKING_UPDATE_FAILED_LOG_MESSAGE, booking_id)
            raise UnprocessableError(BOOKING_UPDATE_ERROR) from database_error
        except Exception:
            await self._session.rollback()
            raise

        logger.info(BOOKING_UPDATED_LOG_MESSAGE, booking_id)
        await notify_booking_changed(
            booking_id=booking_id,
            actor=current_user,
            before=snapshot_before,
            after=snapshot_after,
        )

        return booking_info

    async def get_booking(
        self,
        booking_id: int,
        current_user: User,
    ) -> BookingInfo:
        """Return booking details after checking the current user's access."""
        booking, _ = await self._get_booking_with_access(
            booking_id=booking_id,
            current_user=current_user,
        )
        return BookingInfo.model_validate(booking)

    async def get_bookings(
        self,
        current_user: User,
        *,
        cafe_id: int | None = None,
        user_id: int | None = None,
        show_active: bool | None = None,
    ) -> list[BookingInfo]:
        """Get bookings using filters permitted for the current user's role.

        Clients see only their own active bookings; only cafe_id is honored.
        Managers see bookings in assigned cafes, active by default. Administrators
        see all bookings by default. Staff can filter by owner, cafe and is_active;
        show_active filters the activity flag, not the booking status.
        """
        if current_user.role == UserRole.ADMIN:
            booking_user_id = user_id
            booking_is_active = show_active
            manager_id = None
        elif current_user.role == UserRole.MANAGER:
            booking_user_id = user_id
            booking_is_active = True if show_active is None else show_active
            manager_id = current_user.id
        else:
            booking_user_id = current_user.id
            booking_is_active = True
            manager_id = None

        bookings = await self._crud.get_multi_with_details(
            session=self._session,
            cafe_id=cafe_id,
            user_id=booking_user_id,
            manager_id=manager_id,
            is_active=booking_is_active,
        )
        return [BookingInfo.model_validate(booking) for booking in bookings]
