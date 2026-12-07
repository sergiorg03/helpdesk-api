import smtplib
from types import SimpleNamespace
from unittest.mock import MagicMock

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
