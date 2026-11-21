"""Detecting what has changed in a booking and whether the staff has to be told."""

import datetime as dt
from dataclasses import dataclass, fields
from typing import TYPE_CHECKING

from core.enums import BookingNotificationEvent, BookingStatus

if TYPE_CHECKING:
    from models.booking import Booking

__all__ = ('BookingSnapshot', 'classify_change', 'diff_snapshots')

QUIET_STATUSES = frozenset({BookingStatus.ACTIVE, BookingStatus.COMPLETED})
QUIET_FIELDS = frozenset({'status', 'is_active'})


@dataclass(frozen=True, slots=True)
class BookingSnapshot:
    """The part of a booking which staff is interested in, frozen at some moment."""

    booking_date: dt.date
    guest_number: int
    note: str | None
    status: BookingStatus
    is_active: bool
    tables_slots: frozenset[tuple[int, int]]

    @classmethod
    def from_booking(cls, booking: 'Booking') -> 'BookingSnapshot':
        """Take a snapshot of an ORM booking."""
        return cls(
            booking_date=booking.booking_date,
            guest_number=booking.guest_number,
            note=booking.note,
            status=booking.status,
            is_active=booking.is_active,
            tables_slots=frozenset((link.table_id, link.slot_id) for link in booking.tables_slots),
        )


def diff_snapshots(before: BookingSnapshot, after: BookingSnapshot) -> tuple[str, ...]:
    """Name the fields that differ between two snapshots."""
    return tuple(
        field.name
        for field in fields(BookingSnapshot)
        if getattr(before, field.name) != getattr(after, field.name)
    )


def classify_change(
    before: BookingSnapshot,
    after: BookingSnapshot,
) -> BookingNotificationEvent | None:
    """Decide which notification (if any) a booking change deserves.

    * nothing changed - no notification;
    * the booking was canceled (status ``CANCELED`` or deactivated) - ``CANCELED``;
    * only the status moved to ``ACTIVE`` / ``COMPLETED`` (guests arrived / left) - no notification;
    * anything else (date, time, tables, guests, note, restoring a booking) - ``UPDATED``.
    """
    changed = set(diff_snapshots(before, after))
    if not changed:
        return None

    was_canceled = before.status == BookingStatus.CANCELED or not before.is_active
    is_canceled = after.status == BookingStatus.CANCELED or not after.is_active
    if is_canceled and not was_canceled:
        return BookingNotificationEvent.CANCELED

    if changed <= QUIET_FIELDS and after.status in QUIET_STATUSES and after.is_active:
        return None

    return BookingNotificationEvent.UPDATED
