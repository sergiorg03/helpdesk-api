from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "helpdesk",
    broker=settings.REDIS_URL,      # Redis as message broker
    backend=settings.REDIS_URL,     # Redis as result backend
    include=["app.tasks.notifications"],  # Auto-import tasks module
)

celery_app.conf.update(
    task_serializer="json",          # Use JSON for task serialization
    accept_content=["json"],         # Only accept JSON content
    result_serializer="json",        # Use JSON for result serialization
    timezone=settings.TICKET_REMINDER_TIMEZONE,  # Timezone for beat schedule
    enable_utc=True,                 # Use UTC internally
    task_track_started=True,         # Track task start time
    beat_schedule={
        "daily-ticket-reminders": {
            "task": "notifications.check_ticket_reminders",
            "schedule": crontab(
                hour=settings.TICKET_REMINDER_HOUR,
                minute=settings.TICKET_REMINDER_MINUTE,
            ),
        },
    },
)
