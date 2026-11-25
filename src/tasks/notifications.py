"""Celery tasks of the notification feature."""

import asyncio
from typing import Any

from loguru import logger
from sqlalchemy.exc import InterfaceError, OperationalError

from core.constants import (
    NOTIFICATION_RETRY_BACKOFF_MAX,
    TASK_DISPATCH_DUE_REMINDERS,
    TASK_NOTIFY_BOOKING_EVENT,
    TASK_NOTIFY_USER_DEACTIVATED,
    TASK_SEND_BOOKING_REMINDER,
)
from core.enums import BookingNotificationEvent
from core.logging import log_context
from core.settings import settings
from services.notifications import service
from services.notifications.email_sender import is_permanent_failure, send_email
from services.notifications.service import OutgoingEmail
from tasks.celery_app import celery_app

EMAIL_DISABLED_LOG_MESSAGE = 'E-mail is not configured: task {} does nothing'
EMAIL_SENT_LOG_MESSAGE = 'E-mail "{}" sent to {}'
EMAIL_REJECTED_LOG_MESSAGE = 'E-mail to {} will not be sent, giving up: {}'
EMAIL_RETRY_LOG_MESSAGE = 'E-mail to {} could not be sent now, it will be retried: {}'
REMINDERS_QUEUED_LOG_MESSAGE = 'Queued {} reminder task(s)'
REMINDER_POSTPONED_LOG_MESSAGE = 'Reminder of booking id={} is pending again, the next sweep retries it'

DB_RETRY_ERRORS = (OperationalError, InterfaceError)
"""Transient database errors."""
NETWORK_RETRY_ERRORS = (OSError,)
"""Transient SMTP / network errors (``smtplib.SMTPException`` is an ``OSError`` too)."""
BACKOFF_OPTIONS: dict[str, Any] = {
    'retry_backoff': True,
    'retry_backoff_max': NOTIFICATION_RETRY_BACKOFF_MAX,
    'retry_jitter': True,
    'max_retries': settings.notification_max_retries,
}
RETRY_OPTIONS: dict[str, Any] = {'autoretry_for': DB_RETRY_ERRORS + NETWORK_RETRY_ERRORS, **BACKOFF_OPTIONS}
REMINDER_RETRY_OPTIONS: dict[str, Any] = {'autoretry_for': DB_RETRY_ERRORS, **BACKOFF_OPTIONS}
"""A reminder is not retried by Celery on SMTP failures: the periodic sweep retries it (see the task)."""


def _deliver(email: OutgoingEmail) -> bool:
    """Send the e-mail. Return ``False`` if it was refused for good; raise if it may succeed later."""
    recipients = ', '.join(email.recipients)
    try:
        send_email(email.recipients, email.content)
    except OSError as error:
        if is_permanent_failure(error):
            logger.error(EMAIL_REJECTED_LOG_MESSAGE, recipients, error)
            return False
        logger.warning(EMAIL_RETRY_LOG_MESSAGE, recipients, error)
        raise
    logger.info(EMAIL_SENT_LOG_MESSAGE, email.content.subject, recipients)
    return True


@celery_app.task(name=TASK_NOTIFY_BOOKING_EVENT, **RETRY_OPTIONS)
def notify_booking_event(
    booking_id: int,
    event: str,
    changed_fields: list[str],
    actor_name: str | None = None,
) -> str:
    """Send one email to the recipients of a booking event."""
    with log_context():
        if not settings.email_enabled:
            logger.warning(EMAIL_DISABLED_LOG_MESSAGE, TASK_NOTIFY_BOOKING_EVENT)
            return 'disabled'

        email = asyncio.run(
            service.prepare_booking_event_email(
                booking_id,
                BookingNotificationEvent(event),
                changed_fields,
                actor_name=actor_name,
            )
        )
        if email is None:
            return 'skipped'
        return 'sent' if _deliver(email) else 'rejected'


@celery_app.task(name=TASK_NOTIFY_USER_DEACTIVATED, **RETRY_OPTIONS)
def notify_user_deactivated(user_id: int, canceled_count: int) -> str:
    """Tell the user their account was deactivated."""
    with log_context():
        if not settings.email_enabled:
            logger.warning(EMAIL_DISABLED_LOG_MESSAGE, TASK_NOTIFY_USER_DEACTIVATED)
            return 'disabled'

        email = asyncio.run(service.prepare_user_deactivation_email(user_id, canceled_count))
        if email is None:
            return 'skipped'
        return 'sent' if _deliver(email) else 'rejected'


@celery_app.task(name=TASK_SEND_BOOKING_REMINDER, **REMINDER_RETRY_OPTIONS)
def send_booking_reminder(booking_id: int) -> str:
    """Claim the reminder and e-mail it; on a temporary failure release it for the next sweep."""
    with log_context():
        if not settings.email_enabled:
            logger.warning(EMAIL_DISABLED_LOG_MESSAGE, TASK_SEND_BOOKING_REMINDER)
            return 'disabled'

        email = asyncio.run(service.claim_reminder_email(booking_id))
        if email is None:
            return 'skipped'

        try:
            delivered = _deliver(email)
        except OSError:
            asyncio.run(service.release_reminder(booking_id))
            logger.info(REMINDER_POSTPONED_LOG_MESSAGE, booking_id)
            return 'postponed'
        except Exception:
            asyncio.run(service.release_reminder(booking_id))
            raise
        return 'sent' if delivered else 'rejected'


@celery_app.task(name=TASK_DISPATCH_DUE_REMINDERS, **RETRY_OPTIONS)
def dispatch_due_reminders() -> int:
    """Find the bookings whose reminder is due and queue a ``send_booking_reminder`` task for each."""
    with log_context():
        if not settings.email_enabled:
            logger.debug(EMAIL_DISABLED_LOG_MESSAGE, TASK_DISPATCH_DUE_REMINDERS)
            return 0

        booking_ids = asyncio.run(service.find_due_reminder_ids())
        for booking_id in booking_ids:
            send_booking_reminder.delay(booking_id)
        if booking_ids:
            logger.info(REMINDERS_QUEUED_LOG_MESSAGE, len(booking_ids))
        return len(booking_ids)
