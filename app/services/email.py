import smtplib
import ssl

from email.message import EmailMessage

from app.core.config import settings


def send_email(
    to_email: str,
    subject: str,
    body: str,
) -> None:
    """Send an email via SMTP with TLS/SSL support.

    Validates configuration before attempting to send. Called by Celery tasks
    for async email delivery (ticket assignment, daily reminders).

    Args:
        to_email: Recipient email address.
        subject: Email subject line.
        body: Plain text email body.

    Raises:
        ValueError: If SMTP configuration is incomplete or invalid.
        smtplib.SMTPException: If email delivery fails (retried by Celery task).
    """
    if not settings.SMTP_HOST:
        raise ValueError("SMTP_HOST is not configured")

    if not settings.SMTP_FROM_EMAIL:
        raise ValueError("SMTP_FROM_EMAIL is not configured")

    if settings.SMTP_USE_TLS and settings.SMTP_USE_SSL:
        raise ValueError("SMTP TLS and SSL cannot be enabled simultaneously")

    if bool(settings.SMTP_USER) != bool(settings.SMTP_PASSWORD):
        raise ValueError("SMTP_USER and SMTP_PASSWORD must be configured together")

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = settings.SMTP_FROM_EMAIL
    message["To"] = to_email
    message.set_content(body)

    context = ssl.create_default_context()

    if settings.SMTP_USE_SSL:
        with smtplib.SMTP_SSL(
            settings.SMTP_HOST,
            settings.SMTP_PORT,
            context=context,
            timeout=30,
        ) as server:
            if settings.SMTP_USER:
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)

            server.send_message(message)

    else:
        with smtplib.SMTP(
            settings.SMTP_HOST,
            settings.SMTP_PORT,
            timeout=30,
        ) as server:
            server.ehlo()

            if settings.SMTP_USE_TLS:
                server.starttls(context=context)
                server.ehlo()

            if settings.SMTP_USER:
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)

            server.send_message(message)
