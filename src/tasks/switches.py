"""Celery tasks that move bookings to COMPLETED or CANCELED automatically."""

import asyncio
import datetime as dt

from loguru import logger

from core.constants import BOOKING_TIMEZONE, TASK_ACTIVE_SWITCH, TASK_PENDING_SWITCH
from core.enums import BookingNotificationEvent, BookingStatus
from core.logging import log_context
from core.settings import settings
from crud.booking import booking_crud
from models.booking import Booking
from schemas.booking import BookingUpdate
from services.notifications.dispatcher import notify_canceled_bookings
from services.notifications.service import task_session
from tasks.celery_app import celery_app
from tasks.notifications import RETRY_OPTIONS

BOOKINGS_COMPLETED_MESSAGE = 'Completed {} booking(s) whose time has ended'
BOOKINGS_CANCELED_MESSAGE = 'Canceled {} booking(s) whose guests did not arrive'


def _booking_start(booking: Booking) -> dt.datetime | None:
    """Return when the earliest slot of the booking starts."""
    starts = [link.slot.start_time for link in booking.tables_slots]
    return dt.datetime.combine(booking.booking_date, min(starts), BOOKING_TIMEZONE) if starts else None


def _booking_end(booking: Booking) -> dt.datetime | None:
    """Return when the latest slot of the booking ends."""
    ends = [link.slot.end_time for link in booking.tables_slots]
    return dt.datetime.combine(booking.booking_date, max(ends), BOOKING_TIMEZONE) if ends else None


async def _complete_ended_bookings() -> int:
    """Mark ACTIVE bookings whose last slot has ended as COMPLETED."""
    now = dt.datetime.now(BOOKING_TIMEZONE)
    completed = 0
    async with task_session() as session:
        bookings = await booking_crud.get_multi_with_details(
            session,
            is_active=True,
            status=BookingStatus.ACTIVE,
            booking_date_until=now.date(),
        )
        for booking in bookings:
            end = _booking_end(booking)
            if end is None or now < end:
                continue
            await booking_crud.update_booking(
                booking=booking, booking_in=BookingUpdate(status=BookingStatus.COMPLETED), session=session
            )
            completed += 1
        await session.commit()
    return completed


async def _cancel_missed_bookings() -> int:
    """Cancel BOOKING bookings whose guests are later than allowed."""
    now = dt.datetime.now(BOOKING_TIMEZONE)
    late = dt.timedelta(minutes=settings.late_time)
    canceled = 0
    notify_ids: list[int] = []
    async with task_session() as session:
        bookings = await booking_crud.get_multi_with_details(
            session,
            is_active=True,
            status=BookingStatus.BOOKING,
            booking_date_until=now.date(),
        )
        for booking in bookings:
            start = _booking_start(booking)
            if start is None or now - start < late:
                continue
            await booking_crud.update_booking(
                booking=booking, booking_in=BookingUpdate(status=BookingStatus.CANCELED), session=session
            )
            canceled += 1
            if booking.booking_date == now.date():
                notify_ids.append(booking.id)
        await session.commit()

    await notify_canceled_bookings(notify_ids, None, event=BookingNotificationEvent.AUTO_CANCELED)
    return canceled


@celery_app.task(name=TASK_ACTIVE_SWITCH, **RETRY_OPTIONS)
def bookings_passed_switch() -> int:
    """Periodic: mark ACTIVE bookings whose last slot has ended as COMPLETED."""
    with log_context():
        count = asyncio.run(_complete_ended_bookings())
        if count:
            logger.info(BOOKINGS_COMPLETED_MESSAGE, count)
        return count


@celery_app.task(name=TASK_PENDING_SWITCH, **RETRY_OPTIONS)
def bookings_canceled_switch() -> int:
    """Periodic: cancel BOOKING bookings whose guests did not arrive in time."""
    with log_context():
        count = asyncio.run(_cancel_missed_bookings())
        if count:
            logger.info(BOOKINGS_CANCELED_MESSAGE, count)
        return count
