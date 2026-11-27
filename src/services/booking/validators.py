import datetime as dt

from sqlalchemy.ext.asyncio import AsyncSession

from core.enums import BookingStatus, UserRole
from crud.booking import booking_crud
from crud.cafe import cafe_crud
from exceptions import BadRequestError, ForbiddenError, UnprocessableError
from models.booking import Booking
from models.table import Table
from models.time_slot import TimeSlot
from models.user import User

BOOKING_ACCESS_FORBIDDEN_ERROR = 'You cannot access this booking.'
BOOKING_RESOURCE_CAFE_MISMATCH_ERROR = '{resource_name} does not belong to the selected cafe.'
BOOKING_UPDATE_STATUS_ERROR = 'A booking with status {booking_status} cannot be updated.'
BOOKING_USER_STATUS_CHANGE_ERROR = 'You can only change the booking status to CANCELED.'
BOOKING_UPDATE_TIME_ERROR = 'You cannot change or cancel a booking once it has started.'
BOOKING_USER_OVERLAP_ERROR = 'The user already has a booking at the selected time.'
BOOKING_TABLE_OVERLAP_ERROR = 'The selected table is already booked at this time.'
PAST_BOOKING_START_ERROR = (
    'Booking start {booking_start} is in the past. The current time is {current_datetime}.'
)
BOOKING_CAPACITY_ERROR = 'Not enough seats: {available_seats} available, {required_seats} needed.'
BOOKING_CONFLICT_STATUSES = (
    BookingStatus.BOOKING,
    BookingStatus.ACTIVE,
)
BOOKING_USER_NON_EDITABLE_STATUSES = (
    BookingStatus.ACTIVE,
    BookingStatus.COMPLETED,
    BookingStatus.CANCELED,
)


async def validate_booking_access(
    booking: Booking,
    current_user: User,
    session: AsyncSession,
) -> bool:
    """Check access and return whether staff privileges apply to this booking.

    Administrators have staff access to every booking. Managers have staff
    access only in assigned cafes. In other cafes, managers can access only
    their own bookings with client restrictions. Other users can access only
    their own bookings and receive False.

    The status and time update validators use the returned flag. False means
    owner access with client restrictions, not a denial of access.
    Raise ForbiddenError if neither staff nor owner access is allowed.
    """
    if current_user.role == UserRole.ADMIN:
        return True

    if current_user.role == UserRole.MANAGER:
        is_cafe_manager = await cafe_crud.is_cafe_manager(
            cafe_id=booking.cafe_id,
            manager_id=current_user.id,
            session=session,
        )
        if is_cafe_manager:
            return True

    if booking.user_id != current_user.id:
        raise ForbiddenError(BOOKING_ACCESS_FORBIDDEN_ERROR)

    return False


def validate_booking_resource_cafe(
    booking_resource: Table | TimeSlot,
    cafe_id: int,
    resource_name: str,
) -> None:
    """Check cafe ownership after retrieving an existing, active table or slot."""
    if booking_resource.cafe_id != cafe_id:
        raise BadRequestError(BOOKING_RESOURCE_CAFE_MISMATCH_ERROR.format(resource_name=resource_name))


def validate_booking_update_status(
    booking: Booking,
    *,
    has_staff_access: bool,
    requested_status: BookingStatus | None = None,
) -> None:
    """Validate status changes after checking access to the booking.

    The staff access flag comes from validate_booking_access, including manager
    cafe membership. Staff can update any status. Clients can edit
    only BOOKING records and can explicitly request only CANCELED.
    """
    if has_staff_access:
        return

    booking_status = booking.status
    if booking_status in BOOKING_USER_NON_EDITABLE_STATUSES:
        raise BadRequestError(BOOKING_UPDATE_STATUS_ERROR.format(booking_status=booking_status))

    if requested_status is not None and requested_status != BookingStatus.CANCELED:
        raise ForbiddenError(BOOKING_USER_STATUS_CHANGE_ERROR)


def validate_booking_update_time(
    booking_start: dt.datetime,
    current_datetime: dt.datetime,
    *,
    has_staff_access: bool,
) -> None:
    """Reject client updates once the existing booking has started.

    Both datetime arguments must be timezone-aware.
    booking_start represents the existing booking's start before any changes.
    The staff access flag comes from validate_booking_access, including manager
    cafe membership. Staff bypass this restriction.
    """
    if has_staff_access:
        return

    if booking_start <= current_datetime:
        raise UnprocessableError(BOOKING_UPDATE_TIME_ERROR)


async def validate_user_booking_overlap(
    user_id: int,
    booking_date: dt.date,
    slot: TimeSlot,
    session: AsyncSession,
    exclude_booking_id: int | None = None,
) -> None:
    """Reject a booking that overlaps another booking of the user."""
    has_overlap = await booking_crud.has_user_booking_overlap(
        user_id=user_id,
        booking_date=booking_date,
        slot_start_time=slot.start_time,
        slot_end_time=slot.end_time,
        booking_statuses=BOOKING_CONFLICT_STATUSES,
        session=session,
        exclude_booking_id=exclude_booking_id,
    )
    if has_overlap:
        raise BadRequestError(BOOKING_USER_OVERLAP_ERROR)


async def validate_table_booking_overlap(
    table_id: int,
    booking_date: dt.date,
    slot: TimeSlot,
    session: AsyncSession,
    exclude_booking_id: int | None = None,
) -> None:
    """Reject a booking if the selected table is already occupied."""
    has_overlap = await booking_crud.has_table_booking_overlap(
        table_id=table_id,
        booking_date=booking_date,
        slot_start_time=slot.start_time,
        slot_end_time=slot.end_time,
        booking_statuses=BOOKING_CONFLICT_STATUSES,
        session=session,
        exclude_booking_id=exclude_booking_id,
    )
    if has_overlap:
        raise BadRequestError(BOOKING_TABLE_OVERLAP_ERROR)


def validate_booking_start_time(
    booking_start: dt.datetime,
    current_datetime: dt.datetime,
) -> None:
    """Reject a booking that starts in the past.

    Both datetime arguments must be timezone-aware.
    Comparing naive and aware datetimes raises TypeError.
    """
    if booking_start < current_datetime:
        raise UnprocessableError(
            PAST_BOOKING_START_ERROR.format(booking_start=booking_start, current_datetime=current_datetime)
        )


def validate_booking_capacity(
    guest_number: int, table_ids: set[int], table_capacities: dict[int, int]
) -> None:
    """Ensure selected tables have enough seats for all guests."""
    total_seats = sum(table_capacities[table_id] for table_id in table_ids)

    if total_seats < guest_number:
        raise BadRequestError(
            BOOKING_CAPACITY_ERROR.format(available_seats=total_seats, required_seats=guest_number)
        )
