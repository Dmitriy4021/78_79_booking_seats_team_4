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


class BookingNotificationEvent(StrEnum):
    """Booking events that trigger email notifications."""

    CREATED = 'CREATED'
    UPDATED = 'UPDATED'
    CANCELED = 'CANCELED'
    CANCELED_BY_CAFE_DEACTIVATION = 'CANCELED_BY_CAFE_DEACTIVATION'
    AUTO_CANCELED = 'AUTO_CANCELED'
