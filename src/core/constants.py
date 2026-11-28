from zoneinfo import ZoneInfo

ENCODING = 'utf-8'

SYSTEM_USERNAME = 'SYSTEM'
SYSTEM_USER_ID = '-'

LOG_FILE_NAME = 'app.log'

# User fields restriction
USER_NAME_MAX_LENGTH = 128
USER_NAME_MIN_LENGTH = 3
USER_EMAIL_MAX_LENGTH = 320
USER_ENUM_DEFAULT_LENGTH = 16
USER_HASHED_PASSWORD_MAX_LENGTH = 1024
USER_PASSWORD_MAX_LENGTH = 64
USER_PASSWORD_MIN_LENGTH = 8
USER_PHONE_MAX_LENGTH = 16
USER_TELEGRAM_MAX_LENGTH = 32

# Constants required in schemas
SCHEMAS_NULL_FIELD_ERROR = 'Field {field_name} must not be null.'
USER_USERNAME_PATTERN = r'^([a-zA-Z_])([\w_-])+$'
USER_PHONE_PATTERN = r'\+?\d{1,15}'


MIN_BOOKING_TABLE_SLOTS = 1
BOOKING_TIMEZONE_NAME = 'Europe/Moscow'
BOOKING_TIMEZONE = ZoneInfo(BOOKING_TIMEZONE_NAME)

CAFE_NAME_MIN_LENGTH = 1
CAFE_NAME_MAX_LENGTH = 255
CAFE_ADDRESS_MIN_LENGTH = 1
CAFE_ADDRESS_MAX_LENGTH = 255
CAFE_PHONE_MIN_LENGTH = 1
CAFE_PHONE_MAX_LENGTH = 20

# Media
MEDIA_ALLOWED_FORMATS = frozenset({'JPEG', 'PNG'})  # other formats are optional
MEDIA_JPEG_QUALITY = 85  # 1-95
MEDIA_MULTIPART_OVERHEAD = 64 * 1024  # room for multipart boundaries and headers on top of the file, in bytes

# Redis databases
REDIS_CACHE_DB = 0  # Cache # TODO: Cache is not implemented yet (should we even bother with it?)
REDIS_CACHE_TTL = 5  # Cache lifetime, in seconds
REDIS_CELERY_DB = 1  # Celery broker # TODO: no, it's rabbitmq now
REDIS_CELERY_RESULTS_DB = 2  # Celery results # TODO: currently celery does not have a result backend.

# Notifications
REMINDER_DISABLED = 0  # a special value for ``remind_before_minutes`` field that switches the reminder off
REMINDER_BATCH_SIZE = 500  # how many reminders one periodic sweep may enqueue at once
REMINDER_CHECK_INTERVAL = 60  # how often Celery beat looks for due reminders, in seconds
NOTIFICATION_RETRY_BACKOFF_MAX = 600  # the longest pause between e-mail retries, in seconds
SMTP_TIMEOUT = 15  # timeout of SMTP network operations, in seconds

# Celery task names (shared by the API, which queues tasks, and the workers)
TASK_NOTIFY_BOOKING_EVENT = 'notifications.notify_booking_event'  # sends booking event notifications
TASK_NOTIFY_USER_DEACTIVATED = 'notifications.notify_user_deactivated'  # notifies the deactivated user
TASK_SEND_BOOKING_REMINDER = 'notifications.send_booking_reminder'  # reminds the owner of one booking
TASK_DISPATCH_DUE_REMINDERS = 'notifications.dispatch_due_reminders'  # periodic: finds due reminders
TASK_ACTIVE_SWITCH = 'switches.bookings_passed_switch'
TASK_PENDING_SWITCH = 'switches.bookings_canceled_switch'

# Time units
MINUTES_IN_DAY = 24 * 60
MINUTES_IN_HOUR = 60
