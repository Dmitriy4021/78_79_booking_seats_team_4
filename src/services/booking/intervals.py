import datetime as dt

from exceptions import UnprocessableError

from core.constants import BOOKING_TIMEZONE

INVALID_BOOKING_INTERVAL_ERROR = 'Booking start {booking_start} must be earlier than end {booking_end}.'
PAST_BOOKING_START_ERROR = (
    'Booking start {booking_start} is in the past. The current time is {current_datetime}.'
)
OVERNIGHT_BOOKING_OFFSET_DAYS = 1


def validate_booking_interval(
    booking_start: dt.datetime,
    booking_end: dt.datetime,
) -> None:
    """Validate the chronological order of a booking interval.

    Both datetime arguments must be timezone-aware.
    Comparing naive and aware datetimes raises TypeError.
    """
    if booking_start >= booking_end:
        raise UnprocessableError(
            INVALID_BOOKING_INTERVAL_ERROR.format(booking_start=booking_start, booking_end=booking_end)
        )


def build_booking_interval(
    booking_date: dt.date, slot_start_time: dt.time, slot_end_time: dt.time
) -> tuple[dt.datetime, dt.datetime]:
    """Build a timezone-aware booking interval, including overnight slots."""
    booking_start = dt.datetime.combine(booking_date, slot_start_time, tzinfo=BOOKING_TIMEZONE)
    booking_end = dt.datetime.combine(booking_date, slot_end_time, tzinfo=BOOKING_TIMEZONE)
    if slot_end_time < slot_start_time:
        booking_end = booking_end + dt.timedelta(days=OVERNIGHT_BOOKING_OFFSET_DAYS)
    validate_booking_interval(booking_start, booking_end)
    return (booking_start, booking_end)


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
