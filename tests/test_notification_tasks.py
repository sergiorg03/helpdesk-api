import smtplib
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest

from app.tasks import notifications


def test_check_ticket_reminders_enqueues_emails(monkeypatch):
    technician = SimpleNamespace(
        email="technician@example.com",
        username="technician",
    )

    ticket = SimpleNamespace(
        id="ticket-123",
        title="Test ticket",
        assigned_to=technician,
    )

    class FakeQuery:
        def filter(self, *args):
            return self

        def all(self):
            return [ticket]

    class FakeSession:
        def query(self, model):
            return FakeQuery()

        def close(self):
            pass

        def commit(self):
            pass

    calls = []

    monkeypatch.setattr(
        notifications,
        "SessionLocal",
        FakeSession,
    )
    monkeypatch.setattr(
        notifications.send_email_task,
        "delay",
        lambda **kwargs: calls.append(kwargs),
    )

    result = notifications.check_ticket_reminders()

    assert result == 1
    assert len(calls) == 1
    assert calls[0]["to_email"] == technician.email
    assert ticket.last_reminded_at is not None


def test_check_ticket_reminders_without_tickets(monkeypatch):
    class FakeQuery:
        def filter(self, *args):
            return self

        def all(self):
            return []

    class FakeSession:
        def query(self, model):
            return FakeQuery()

        def close(self):
            pass

        def commit(self):
            pass

    monkeypatch.setattr(
        notifications,
        "SessionLocal",
        FakeSession,
    )

    result = notifications.check_ticket_reminders()

    assert result == 0


def test_check_ticket_reminders_skips_recently_reminded_ticket(monkeypatch):
    class FakeQuery:
        def filter(self, *args):
            return self

        def all(self):
            return []

    class FakeSession:
        def query(self, model):
            return FakeQuery()

        def close(self):
            pass

        def commit(self):
            pass

    calls = []

    monkeypatch.setattr(notifications, "SessionLocal", FakeSession)
    monkeypatch.setattr(
        notifications.send_email_task,
        "delay",
        lambda **kwargs: calls.append(kwargs),
    )

    result = notifications.check_ticket_reminders()

    assert result == 0
    assert calls == []


def test_notification_returns_message():
    result = notifications.test_notification.run("Celery is working")

    assert result == "Celery is working"


def test_send_email_task_calls_email(monkeypatch):
    calls = []

    monkeypatch.setattr(
        notifications,
        "send_email",
        lambda **kwargs: calls.append(kwargs),
    )

    result = notifications.send_email_task.run(
        to_email="technician@example.com",
        subject="Ticket reminder",
        body="You have a pending ticket",
    )

    assert result == "Email sent to technician@example.com"
    assert calls == [
        {
            "to_email": "technician@example.com",
            "subject": "Ticket reminder",
            "body": "You have a pending ticket",
        }
    ]


def test_send_email_task_propagates_smtp_errors(monkeypatch):
    def failing_send_email(**kwargs):
        raise smtplib.SMTPException("SMTP unavailable")

    monkeypatch.setattr(
        notifications,
        "send_email",
        failing_send_email,
    )

    with pytest.raises(smtplib.SMTPException, match="SMTP unavailable"):
        notifications.send_email_task.run(
            to_email="technician@example.com",
            subject="Ticket reminder",
            body="Reminder",
        )


def test_check_ticket_reminders_closes_session_on_error(monkeypatch):
    session = MagicMock()
    session.query.side_effect = RuntimeError("Database unavailable")

    monkeypatch.setattr(
        notifications,
        "SessionLocal",
        lambda: session,
    )

    with pytest.raises(RuntimeError, match="Database unavailable"):
        notifications.check_ticket_reminders()

    session.close.assert_called_once()
    session.commit.assert_not_called()


def test_check_ticket_reminders_closes_session_if_enqueue_fails(monkeypatch):
    technician = SimpleNamespace(
        email="technician@example.com",
        username="technician",
    )

    ticket = SimpleNamespace(
        id="ticket-123",
        title="Test ticket",
        assigned_to=technician,
    )

    session = MagicMock()
    session.query.return_value.filter.return_value.all.return_value = [ticket]

    monkeypatch.setattr(
        notifications,
        "SessionLocal",
        lambda: session,
    )

    def failing_delay(**kwargs):
        raise RuntimeError("Celery unavailable")

    monkeypatch.setattr(
        notifications.send_email_task,
        "delay",
        failing_delay,
    )

    with pytest.raises(RuntimeError, match="Celery unavailable"):
        notifications.check_ticket_reminders()

    session.close.assert_called_once()
    session.commit.assert_not_called()


def test_send_password_reset_email_task(monkeypatch):
    user = SimpleNamespace(
        email="user@example.com",
        is_active=True,
    )
    session = MagicMock()
    session.scalar.return_value = user

    monkeypatch.setattr(notifications, "SessionLocal", lambda: session)
    monkeypatch.setattr(
        notifications.settings,
        "password_reset_base_url",
        "https://example.com/reset",
    )
    monkeypatch.setattr(
        notifications.password_reset_service,
        "create_password_reset_token",
        lambda db, user: "test-token",
    )

    send_email_mock = Mock()
    monkeypatch.setattr(notifications, "send_email", send_email_mock)

    result = notifications.send_password_reset_email_task.run(
        to_email="user@example.com"
    )

    assert result == "Password reset email sent to user@example.com"
    session.close.assert_called_once()
    send_email_mock.assert_called_once()

    kwargs = send_email_mock.call_args.kwargs
    assert kwargs["to_email"] == "user@example.com"
    assert kwargs["subject"] == "HelpDesk API - Password reset"
    assert "test-token" in kwargs["body"]


@pytest.mark.parametrize(
    "user",
    [
        None,
        SimpleNamespace(email="inactive@example.com", is_active=False),
    ],
)
def test_send_password_reset_email_task_skips_invalid_user(
    monkeypatch,
    user,
):
    session = MagicMock()
    session.scalar.return_value = user

    monkeypatch.setattr(notifications, "SessionLocal", lambda: session)
    send_email_mock = Mock()
    monkeypatch.setattr(notifications, "send_email", send_email_mock)

    result = notifications.send_password_reset_email_task.run(
        to_email="user@example.com"
    )

    assert result == "Password reset request processed"
    send_email_mock.assert_not_called()
    session.close.assert_called_once()


def test_send_password_reset_email_task_requires_base_url(monkeypatch):
    user = SimpleNamespace(
        email="user@example.com",
        is_active=True,
    )

    session = MagicMock()
    session.scalar.return_value = user

    monkeypatch.setattr(
        notifications,
        "SessionLocal",
        lambda: session,
    )
    monkeypatch.setattr(
        notifications.settings,
        "password_reset_base_url",
        "",
    )

    with pytest.raises(
        ValueError,
        match="PASSWORD_RESET_BASE_URL",
    ):
        notifications.send_password_reset_email_task.run(
            to_email="user@example.com",
        )

    session.close.assert_called_once()


def test_check_ticket_reminders_skips_ticket_without_technician(
    monkeypatch,
):
    ticket = SimpleNamespace(
        id="ticket-456",
        title="Unassigned ticket",
        assigned_to=None,
    )

    class FakeQuery:
        def filter(self, *args):
            return self

        def all(self):
            return [ticket]

    class FakeSession:
        def query(self, model):
            return FakeQuery()

        def close(self):
            pass

        def commit(self):
            pass

    calls = []

    monkeypatch.setattr(
        notifications,
        "SessionLocal",
        FakeSession,
    )
    monkeypatch.setattr(
        notifications.send_email_task,
        "delay",
        lambda **kwargs: calls.append(kwargs),
    )

    result = notifications.check_ticket_reminders()

    assert result == 1
    assert calls == []
