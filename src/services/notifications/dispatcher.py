"""The API side of the notifications: asks Celery workers to send e-mails."""

import asyncio
from collections.abc import Sequence
from typing import TYPE_CHECKING

from loguru import logger

from core.constants import SYSTEM_USERNAME, TASK_NOTIFY_BOOKING_EVENT, TASK_NOTIFY_USER_DEACTIVATED
from core.enums import BookingNotificationEvent
from core.settings import settings
from services.notifications.changes import BookingSnapshot, classify_change, diff_snapshots
from tasks.celery_app import celery_app

if TYPE_CHECKING:
    from models.user import User

DISABLED_LOG_MESSAGE = 'E-mail is not configured: skipped {} for id={}'
ENQUEUED_LOG_MESSAGE = 'Queued {} for id={}'
ENQUEUE_FAILED_LOG_MESSAGE = 'Could not queue {} for id={}: the changes are saved'


async def notify_booking_created(booking_id: int, actor: 'User') -> None:
    """Announce a new booking to the managers."""
    await _enqueue_booking_event(booking_id, BookingNotificationEvent.CREATED, (), actor)


async def notify_booking_changed(
    booking_id: int,
    actor: 'User | None',
    before: BookingSnapshot,
    after: BookingSnapshot,
) -> None:
    """Announce a booking change (or cancellation) to the managers, if it is worth it."""
    event = classify_change(before, after)
    if event is None:
        return
    await _enqueue_booking_event(booking_id, event, diff_snapshots(before, after), actor)


async def notify_canceled_bookings(
    booking_ids: Sequence[int],
    actor: 'User | None',
    event: BookingNotificationEvent = BookingNotificationEvent.CANCELED,
) -> None:
    """Queue a notification for each canceled booking; ``actor=None`` means the system canceled them."""
    for booking_id in booking_ids:
        await _enqueue_booking_event(booking_id, event, ('status',), actor)


async def notify_user_deactivated(user_id: int, canceled_count: int) -> None:
    """Queue one account notification after the deactivation commits."""
    await _publish(TASK_NOTIFY_USER_DEACTIVATED, user_id, canceled_count)


async def _enqueue_booking_event(
    booking_id: int,
    event: BookingNotificationEvent,
    changed_fields: Sequence[str],
    actor: 'User | None',
) -> None:
    """Queue a booking event e-mail; ``actor=None`` shows the system as the author."""
    actor_name = actor.username if actor is not None else SYSTEM_USERNAME
    await _publish(TASK_NOTIFY_BOOKING_EVENT, booking_id, event.value, list(changed_fields), actor_name)


async def _publish(task_name: str, target_id: int, *task_args: int | str | list[str]) -> None:
    """Queue the notification task. A broker failure is logged and never breaks the request."""
    if not settings.email_enabled:
        logger.debug(DISABLED_LOG_MESSAGE, task_name, target_id)
        return

    try:
        await asyncio.to_thread(
            celery_app.send_task,
            task_name,
            args=[target_id, *task_args],
            retry=False,
        )
    except Exception:
        logger.exception(ENQUEUE_FAILED_LOG_MESSAGE, task_name, target_id)
        return
    logger.info(ENQUEUED_LOG_MESSAGE, task_name, target_id)
