"""The Celery application: broker, reliability options and the periodic schedule."""

from typing import Any

from celery import Celery
from celery.signals import setup_logging

from core.constants import (
    BOOKING_TIMEZONE_NAME,
    REMINDER_CHECK_INTERVAL,
    TASK_ACTIVE_SWITCH,
    TASK_DISPATCH_DUE_REMINDERS,
    TASK_PENDING_SWITCH,
)
from core.logging import configure_loguru
from core.settings import settings

celery_app = Celery(
    main='cafe_seat_booking',
    broker=settings.broker_url,
    include=['tasks.notifications', 'tasks.switches'],
)

celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    timezone=BOOKING_TIMEZONE_NAME,
    enable_utc=True,
    # Reliability
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
    broker_connection_timeout=2,
    # Flower Events
    worker_send_task_events=True,
    task_send_sent_event=True,
    # Periodic tasks
    beat_schedule={
        'dispatch-due-booking-reminders': {
            'task': TASK_DISPATCH_DUE_REMINDERS,
            'schedule': float(REMINDER_CHECK_INTERVAL),
            'options': {'expires': float(REMINDER_CHECK_INTERVAL)},
        },
        'switches-to-completed-booking-status': {
            'task': TASK_ACTIVE_SWITCH,
            'schedule': float(settings.polling_rate),
        },
        'switches-to-canceled-booking-status': {
            'task': TASK_PENDING_SWITCH,
            'schedule': float(settings.polling_rate),
        },
    },
)


@setup_logging.connect
def configure_worker_logging(**_: Any) -> None:
    """Use the application's logging (console + rotated file) in Celery workers and in beat."""
    configure_loguru()
