import smtplib

from app.core.celery_app import celery_app
from app.core.config import settings
from app.services.email import send_email

from datetime import datetime, timedelta, timezone

from app.db.session import SessionLocal
from app.models import Ticket
from app.models.enums import TicketStatus


@celery_app.task(name="notifications.test_notification")
def test_notification(message: str) -> str:
    print(f"Notification: {message}")
    return message


@celery_app.task(
    name="notifications.send_email",
    autoretry_for=(smtplib.SMTPException, OSError),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def send_email_task(
    to_email: str,
    subject: str,
    body: str,
) -> str:
    send_email(
        to_email=to_email,
        subject=subject,
        body=body,
    )

    return f"Email sent to {to_email}"


@celery_app.task(name="notifications.check_ticket_reminders")
def check_ticket_reminders() -> int:
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=settings.TICKET_REMINDER_INTERVAL_HOURS)

    db = SessionLocal()

    try:
        tickets = (
            db.query(Ticket)
            .filter(
                Ticket.status.in_(["OPEN", "PENDING"]),
                Ticket.created_at <= cutoff,
                Ticket.assigned_to_id.isnot(None),
            )
            .all()
        )

        for ticket in tickets:
            technician = ticket.assigned_to

            send_email_task.delay(
                to_email=technician.email,
                subject=f"Pending ticket reminder: {ticket.title}",
                body=(
                    f"Hello {technician.username},\n\n"
                    f"Ticket {ticket.title} has been pending for "
                    f"more than {settings.TICKET_REMINDER_INTERVAL_HOURS} hours.\n"
                    f"Ticket ID: {ticket.id}"
                ),
            )

        return len(tickets)

    finally:
        db.close()
