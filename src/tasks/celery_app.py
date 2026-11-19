from celery import Celery

from core.settings import settings

celery_app = Celery(
    'cafe_seat_booking',
    broker=settings.broker_url,
    include=['tasks.notifications'],
)

celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='Europe/Moscow',
    enable_utc=True,
    task_track_started=True,
    result_expires=86400,
)
