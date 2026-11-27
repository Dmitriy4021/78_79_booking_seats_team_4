"""Business logic of the notifications, executed by Celery workers."""

import datetime as dt
import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

from loguru import logger
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from core.constants import BOOKING_TIMEZONE, MINUTES_IN_DAY, REMINDER_BATCH_SIZE, REMINDER_DISABLED
from core.enums import BookingNotificationEvent, BookingStatus
from core.settings import settings
from crud.booking import booking_crud
from crud.cafe import cafe_crud
from crud.user import user_crud
from services.notifications.templates import (
    RenderedEmail,
    booking_start,
    render_auto_cancellation,
    render_cafe_cancellation,
    render_reminder,
    render_staff_notification,
    render_user_deactivation,
)

if TYPE_CHECKING:
    from models.booking import Booking

_engine = create_async_engine(settings.db_url, poolclass=NullPool)
task_session = async_sessionmaker(_engine, expire_on_commit=False)

BOOKING_MISSING_LOG_MESSAGE = 'Notification skipped: booking id={} not found'
NO_RECIPIENTS_LOG_MESSAGE = 'Nobody to notify about booking id={} ({})'
BOOKING_NOT_CANCELED_LOG_MESSAGE = 'Notification skipped: booking id={} is no longer canceled'
STAFF_EMAIL_PREPARED_LOG_MESSAGE = 'Prepared an e-mail to {} manager(s) about booking id={} ({})'
REMINDER_SKIPPED_LOG_MESSAGE = 'Reminder of booking id={} skipped: the owner has no e-mail or it is not due'
REMINDER_ALREADY_CLAIMED_LOG_MESSAGE = 'Reminder of booking id={} is not pending (sent, canceled or off)'
REMINDER_CLAIMED_LOG_MESSAGE = 'Reminder of booking id={} claimed, to {}'
REMINDER_RELEASED_LOG_MESSAGE = 'Reminder of booking id={} released to be sent again'
DUE_REMINDERS_LOG_MESSAGE = 'Found {} booking(s) whose reminder is due'
DUE_REMINDERS_TRUNCATED_LOG_MESSAGE = 'More reminders are due than {} - the rest waits for the next sweep'
USER_DEACTIVATION_EMAIL_SKIPPED_LOG_MESSAGE = (
    'Account deactivation notification skipped: user id={} not found or has no email'
)


@dataclass(frozen=True, slots=True)
class OutgoingEmail:
    """A rendered e-mail and who gets it."""

    recipients: tuple[str, ...]
    content: RenderedEmail


def _is_reminder_due(booking: 'Booking', now: dt.datetime) -> bool:
    """Whether ``now`` is between ``remind_before_minutes`` before the start and the start."""
    start = booking_start(booking)
    if start is None or booking.remind_before_minutes <= REMINDER_DISABLED:
        return False
    return start - dt.timedelta(minutes=booking.remind_before_minutes) <= now < start


async def prepare_booking_event_email(
    booking_id: int,
    event: BookingNotificationEvent,
    changed_fields: Sequence[str] = (),
    *,
    actor_name: str | None = None,
) -> OutgoingEmail | None:
    """Prepare an email for the booking owner or cafe managers, depending on the event."""
    async with task_session() as session:
        booking = await booking_crud.get_with_details(booking_id, session)
        if booking is None:
            logger.warning(BOOKING_MISSING_LOG_MESSAGE, booking_id)
            return None

        if event in (
            BookingNotificationEvent.CANCELED_BY_CAFE_DEACTIVATION,
            BookingNotificationEvent.AUTO_CANCELED,
        ):
            if booking.status != BookingStatus.CANCELED:
                logger.info(BOOKING_NOT_CANCELED_LOG_MESSAGE, booking_id)
                return None
            recipient = booking.user.email
            if not recipient:
                logger.info(NO_RECIPIENTS_LOG_MESSAGE, booking_id, event)
                return None
            content = (
                render_auto_cancellation(booking, settings.late_time)
                if event == BookingNotificationEvent.AUTO_CANCELED
                else render_cafe_cancellation(booking)
            )
            return OutgoingEmail(recipients=(recipient,), content=content)

        contacts = await cafe_crud.get_manager_contacts(booking.cafe_id, session)
        if not contacts:
            logger.info(NO_RECIPIENTS_LOG_MESSAGE, booking_id, event)
            return None

        content = render_staff_notification(
            booking,
            event,
            changed_fields=changed_fields,
            actor_name=actor_name,
        )
    logger.info(STAFF_EMAIL_PREPARED_LOG_MESSAGE, len(contacts), booking_id, event)
    return OutgoingEmail(recipients=tuple(contact.email for contact in contacts), content=content)


async def prepare_user_deactivation_email(user_id: int, canceled_count: int) -> OutgoingEmail | None:
    """Load the account with its email after deactivation has committed."""
    async with task_session() as session:
        user = await user_crud.get(user_id, session, is_active=None)
        if user is None or not user.email:
            logger.info(USER_DEACTIVATION_EMAIL_SKIPPED_LOG_MESSAGE, user_id)
            return None
        return OutgoingEmail(recipients=(user.email,), content=render_user_deactivation(canceled_count))


async def find_due_reminder_ids(*, now: dt.datetime | None = None) -> list[int]:
    """Find bookings whose reminder has to be sent right now."""
    now = (now or dt.datetime.now(BOOKING_TIMEZONE)).astimezone(BOOKING_TIMEZONE)
    horizon_days = math.ceil(settings.reminder_max_minutes / MINUTES_IN_DAY) + 1
    async with task_session() as session:
        # One extra row tells whether the batch had to be cut.
        due_ids = await booking_crud.get_due_reminder_ids(
            session,
            now=now,
            date_from=now.date(),
            date_to=now.date() + dt.timedelta(days=horizon_days),
            limit=REMINDER_BATCH_SIZE + 1,
        )
    if len(due_ids) > REMINDER_BATCH_SIZE:
        logger.warning(DUE_REMINDERS_TRUNCATED_LOG_MESSAGE, REMINDER_BATCH_SIZE)
        due_ids = due_ids[:REMINDER_BATCH_SIZE]
    logger.info(DUE_REMINDERS_LOG_MESSAGE, len(due_ids))
    return due_ids


async def claim_reminder_email(booking_id: int, *, now: dt.datetime | None = None) -> OutgoingEmail | None:
    """Claim the reminder of a booking and prepare the e-mail for its owner."""
    now = now or dt.datetime.now(BOOKING_TIMEZONE)
    async with task_session() as session:
        booking = await booking_crud.get_with_details(booking_id, session)
        if booking is None:
            logger.warning(BOOKING_MISSING_LOG_MESSAGE, booking_id)
            return None

        await booking_crud.lock_booking_user(booking.user_id, session)
        booking = await booking_crud.get_with_details(booking_id, session)
        if booking is None:
            logger.warning(BOOKING_MISSING_LOG_MESSAGE, booking_id)
            return None

        recipient = booking.user.email
        if not recipient or not booking.user.is_active or not _is_reminder_due(booking, now):
            logger.info(REMINDER_SKIPPED_LOG_MESSAGE, booking_id)
            return None

        content = render_reminder(booking)
        claimed = await booking_crud.claim_reminder(booking_id, now, session)
        await session.commit()

    if not claimed:
        logger.info(REMINDER_ALREADY_CLAIMED_LOG_MESSAGE, booking_id)
        return None
    logger.info(REMINDER_CLAIMED_LOG_MESSAGE, booking_id, recipient)
    return OutgoingEmail(recipients=(recipient,), content=content)


async def release_reminder(booking_id: int) -> None:
    """Make a claimed reminder pending again, so a later sweep sends it."""
    async with task_session() as session:
        await booking_crud.release_reminder(booking_id, session)
        await session.commit()
    logger.info(REMINDER_RELEASED_LOG_MESSAGE, booking_id)
