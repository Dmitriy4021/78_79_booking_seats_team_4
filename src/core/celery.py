from urllib.parse import quote

from celery import Celery

from core.constants import REDIS_CELERY_DB, REDIS_CELERY_RESULTS_DB
from core.settings import settings

redis_password = quote(settings.redis_password or '', safe='')

broker_url = f'redis://:{redis_password}@{settings.redis_host}:{settings.redis_port}/{REDIS_CELERY_DB}'

result_backend = (
    f'redis://:{redis_password}@{settings.redis_host}:{settings.redis_port}/{REDIS_CELERY_RESULTS_DB}'
)

celery_app = Celery(
    'cafe_seat_booking',
    broker=broker_url,
    backend=result_backend,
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

# celery_app.autodiscover_tasks(['tasks.test'])
celery_app.conf.imports = (
    'tasks.test',
    'tasks.booking',
    'tasks.media',
)
