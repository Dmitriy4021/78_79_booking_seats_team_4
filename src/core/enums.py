from enum import StrEnum


class UserRole(StrEnum):
    """Roles of the system users."""

    ADMIN = 'ADMIN'
    MANAGER = 'MANAGER'
    USER = 'USER'


class BookingStatus(StrEnum):
    """Possible booking statuses."""

    BOOKING = 'BOOKING'
    CANCELED = 'CANCELED'
    ACTIVE = 'ACTIVE'
    COMPLETED = 'COMPLETED'
