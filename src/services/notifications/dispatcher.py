"""The API side of the notifications: asks Celery workers to send e-mails."""

import asyncio
from collections.abc import Sequence
from typing import TYPE_CHECKING

from loguru import logger

from core.constants import TASK_NOTIFY_BOOKING_EVENT
from core.enums import BookingNotificationEvent
from core.settings import settings
from services.notifications.changes import BookingSnapshot, classify_change, diff_snapshots
from tasks.celery_app import celery_app

if TYPE_CHECKING:
    from models.user import User

PUBLISH_RETRY_POLICY = {
    'max_retries': 2,
    'interval_start': 0,
    'interval_step': 0.2,
    'interval_max': 1,
}

DISABLED_LOG_MESSAGE = 'E-mail is not configured, booking id={} ({}) is not announced'
ENQUEUED_LOG_MESSAGE = 'Queued notification about booking id={} ({})'
ENQUEUE_FAILED_LOG_MESSAGE = 'Could not queue notification about booking id={} ({}): the booking is saved'


async def notify_booking_created(booking_id: int, actor: 'User') -> None:
    """Announce a new booking to the managers."""
    await _enqueue(booking_id, BookingNotificationEvent.CREATED, (), actor)


async def notify_booking_changed(
    booking_id: int,
    actor: 'User',
    before: BookingSnapshot,
    after: BookingSnapshot,
) -> None:
    """Announce a booking change (or cancellation) to the managers, if it is worth it."""
    event = classify_change(before, after)
    if event is None:
        return
    await _enqueue(booking_id, event, diff_snapshots(before, after), actor)


async def _enqueue(
    booking_id: int,
    event: BookingNotificationEvent,
    changed_fields: Sequence[str],
    actor: 'User',
) -> None:
    """Queue the notification task. A broker failure is logged and never breaks the request."""
    if not settings.email_enabled:
        logger.debug(DISABLED_LOG_MESSAGE, booking_id, event)
        return

    try:
        await asyncio.to_thread(
            celery_app.send_task,
            TASK_NOTIFY_BOOKING_EVENT,
            args=[booking_id, event.value, list(changed_fields), actor.username],
            retry=True,
            retry_policy=PUBLISH_RETRY_POLICY,
        )
    except Exception:
        logger.exception(ENQUEUE_FAILED_LOG_MESSAGE, booking_id, event)
        return
    logger.info(ENQUEUED_LOG_MESSAGE, booking_id, event)
