import smtplib
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.core.celery_app import celery_app
from app.core.config import settings
from app.db.session import SessionLocal
from app.models import Ticket, User
from app.services import password_reset as password_reset_service
from app.services.email import send_email


@celery_app.task(name="notifications.test_notification")
def test_notification(message: str) -> str:
    """Simple test task for verifying Celery worker connectivity.

    Args:
        message: Test message to print and return.

    Returns:
        The input message.
    """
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
    """Send an email asynchronously with automatic retry on failure.

    Configured with exponential backoff retry (max 3 attempts) for
    transient SMTP/network errors.

    Args:
        to_email: Recipient email address.
        subject: Email subject line.
        body: Plain text email body.

    Returns:
        Success message with recipient email.

    Raises:
        ValueError: If SMTP config is invalid (not retried).
        smtplib.SMTPException: Retried up to 3 times with backoff.
    """
    send_email(
        to_email=to_email,
        subject=subject,
        body=body,
    )

    return f"Email sent to {to_email}"


@celery_app.task(name="notifications.check_ticket_reminders")
def check_ticket_reminders() -> int:
    """Daily scheduled task to remind technicians of stale tickets.

    Runs via Celery Beat at configured hour/minute (default 9:00 Europe/Madrid).
    Finds OPEN/PENDING tickets assigned to technicians that haven't been
    updated for TICKET_REMINDER_INTERVAL_HOURS (default 24h) and sends
    reminder emails to the assigned technicians.

    Returns:
        Number of reminder emails sent.
    """
    now = datetime.now(UTC)
    cutoff = now - timedelta(hours=settings.TICKET_REMINDER_INTERVAL_HOURS)

    db = SessionLocal()

    try:
        tickets = (
            db.query(Ticket)
            .filter(
                Ticket.status.in_(["OPEN", "PENDING"]),
                Ticket.created_at <= cutoff,
                Ticket.assigned_to_id.isnot(None),
                (
                    (Ticket.last_reminded_at.is_(None))
                    | (Ticket.last_reminded_at <= cutoff)
                ),
            )
            .all()
        )

        for ticket in tickets:
            technician = ticket.assigned_to

            if technician is None:
                continue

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

            ticket.last_reminded_at = now

        db.commit()

        return len(tickets)

    finally:
        db.close()


@celery_app.task(
    name="notifications.send_password_reset_email",
    autoretry_for=(smtplib.SMTPException, OSError),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def send_password_reset_email_task(to_email: str) -> str:
    """Generate and send a password reset email when the account exists."""

    db = SessionLocal()

    try:
        user = db.scalar(select(User).where(User.email == to_email))

        if user is None or not user.is_active:
            return "Password reset request processed"

        if not settings.password_reset_base_url:
            raise ValueError("PASSWORD_RESET_BASE_URL is not configured")

        raw_token = password_reset_service.create_password_reset_token(
            db=db,
            user=user,
        )

        reset_url = f"{settings.password_reset_base_url.rstrip('/')}?token={raw_token}"

        send_email(
            to_email=user.email,
            subject="HelpDesk API - Password reset",
            body=(
                "Hello,\n\n"
                "We received a request to reset your password.\n\n"
                f"Use the following link to reset it:\n{reset_url}\n\n"
                "This link expires in "
                f"{settings.password_reset_token_expire_minutes} minutes "
                "and can only be used once.\n\n"
                "If you did not request this change, ignore this email.\n"
            ),
        )

        return f"Password reset email sent to {user.email}"

    finally:
        db.close()
