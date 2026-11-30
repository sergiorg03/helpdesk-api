from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "helpdesk",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["app.tasks.notifications"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone=settings.TICKET_REMINDER_TIMEZONE,
    enable_utc=True,
    task_track_started=True,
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
