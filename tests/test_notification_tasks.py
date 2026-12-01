from types import SimpleNamespace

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
