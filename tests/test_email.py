import smtplib
from email.message import EmailMessage
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.services import email as email_service


@pytest.fixture
def smtp_settings(monkeypatch):
    """Provide isolated SMTP settings for email tests."""
    settings = SimpleNamespace(
        SMTP_HOST="smtp.example.com",
        SMTP_PORT=587,
        SMTP_FROM_EMAIL="noreply@example.com",
        SMTP_USER="user@example.com",
        SMTP_PASSWORD="test-password",
        SMTP_USE_TLS=False,
        SMTP_USE_SSL=False,
    )

    monkeypatch.setattr(email_service, "settings", settings)
    return settings


@pytest.fixture
def smtp_server(monkeypatch):
    """Mock the SMTP server and its context manager."""
    server = MagicMock()
    smtp_class = MagicMock()
    smtp_class.return_value.__enter__.return_value = server

    monkeypatch.setattr(email_service.smtplib, "SMTP", smtp_class)

    return server, smtp_class


def test_send_email_requires_smtp_host(smtp_settings):
    smtp_settings.SMTP_HOST = ""

    with pytest.raises(ValueError, match="SMTP_HOST is not configured"):
        email_service.send_email(
            "user@example.com",
            "Test subject",
            "Test body",
        )


def test_send_email_requires_sender_address(smtp_settings):
    smtp_settings.SMTP_FROM_EMAIL = ""

    with pytest.raises(ValueError, match="SMTP_FROM_EMAIL is not configured"):
        email_service.send_email(
            "user@example.com",
            "Test subject",
            "Test body",
        )


def test_send_email_rejects_tls_and_ssl_together(smtp_settings):
    smtp_settings.SMTP_USE_TLS = True
    smtp_settings.SMTP_USE_SSL = True

    with pytest.raises(
        ValueError,
        match="SMTP TLS and SSL cannot be enabled simultaneously",
    ):
        email_service.send_email(
            "user@example.com",
            "Test subject",
            "Test body",
        )


@pytest.mark.parametrize(
    ("smtp_user", "smtp_password"),
    [
        ("user@example.com", ""),
        ("", "test-password"),
    ],
)
def test_send_email_requires_user_and_password_together(
    smtp_settings,
    smtp_user,
    smtp_password,
):
    smtp_settings.SMTP_USER = smtp_user
    smtp_settings.SMTP_PASSWORD = smtp_password

    with pytest.raises(
        ValueError,
        match="SMTP_USER and SMTP_PASSWORD must be configured together",
    ):
        email_service.send_email(
            "user@example.com",
            "Test subject",
            "Test body",
        )


def test_send_email_without_tls(smtp_settings, smtp_server):
    server, smtp_class = smtp_server
    context = MagicMock()

    smtp_settings.SMTP_USER = ""
    smtp_settings.SMTP_PASSWORD = ""

    smtp_settings.SMTP_USE_TLS = False

    smtp_settings.SMTP_USE_SSL = False

    smtp_settings.SMTP_PORT = 25

    email_service.ssl.create_default_context = MagicMock(return_value=context)

    email_service.send_email(
        "recipient@example.com",
        "Test subject",
        "Test body",
    )

    smtp_class.assert_called_once_with(
        "smtp.example.com",
        25,
        timeout=30,
    )

    server.ehlo.assert_called_once_with()
    server.starttls.assert_not_called()
    server.login.assert_not_called()
    server.send_message.assert_called_once()

    message = server.send_message.call_args.args[0]

    assert isinstance(message, EmailMessage)
    assert message["Subject"] == "Test subject"
    assert message["From"] == "noreply@example.com"
    assert message["To"] == "recipient@example.com"
    assert message.get_content() == "Test body\n"


def test_send_email_with_tls(smtp_settings, smtp_server, monkeypatch):
    server, smtp_class = smtp_server
    context = MagicMock()

    smtp_settings.SMTP_USE_TLS = True

    monkeypatch.setattr(
        email_service.ssl,
        "create_default_context",
        MagicMock(return_value=context),
    )

    email_service.send_email(
        "recipient@example.com",
        "TLS subject",
        "TLS body",
    )

    smtp_class.assert_called_once_with(
        "smtp.example.com",
        587,
        timeout=30,
    )

    assert server.ehlo.call_count == 2

    server.starttls.assert_called_once_with(context=context)
    server.login.assert_called_once_with(
        "user@example.com",
        "test-password",
    )
    server.send_message.assert_called_once()


def test_send_email_with_ssl(smtp_settings, monkeypatch):
    server = MagicMock()
    smtp_class = MagicMock()
    smtp_class.return_value.__enter__.return_value = server

    context = MagicMock()

    monkeypatch.setattr(
        email_service.smtplib,
        "SMTP_SSL",
        smtp_class,
    )

    monkeypatch.setattr(
        email_service.ssl,
        "create_default_context",
        MagicMock(return_value=context),
    )

    smtp_settings.SMTP_USE_SSL = True

    email_service.send_email(
        "recipient@example.com",
        "SSL subject",
        "SSL body",
    )

    smtp_class.assert_called_once_with(
        "smtp.example.com",
        587,
        context=context,
        timeout=30,
    )

    server.login.assert_called_once_with(
        "user@example.com",
        "test-password",
    )

    server.send_message.assert_called_once()
    server.ehlo.assert_not_called()
    server.starttls.assert_not_called()


def test_send_email_propagates_smtp_errors(smtp_settings, smtp_server):
    server, _ = smtp_server

    server.send_message.side_effect = smtplib.SMTPException("SMTP delivery failed")

    with pytest.raises(smtplib.SMTPException, match="SMTP delivery failed"):
        email_service.send_email(
            "recipient@example.com",
            "Test subject",
            "Test body",
        )
