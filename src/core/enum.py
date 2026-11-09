from enum import StrEnum


class BookingStatus(StrEnum):
    """Possible booking statuses."""

    BOOKING = 'BOOKING'
    CANCELED = 'CANCELED'
    ACTIVE = 'ACTIVE'
    COMPLETED = 'COMPLETED'
