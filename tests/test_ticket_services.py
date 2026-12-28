from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.models import User
from app.repositories import ticket as ticket_repository
from app.services import ticket as ticket_service


def create_test_user(db_session, username, role):
    user = User(
        username=username,
        email=f"{username}@example.com",
        hashed_password="fake_hash",
        role=role,
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    return user


def create_test_ticket(db_session, user, title="Test ticket"):
    return ticket_service.create_ticket(
        db_session,
        {
            "title": title,
            "description": "This is a test ticket description.",
        },
        user,
    )


def test_customer_can_create_ticket(db_session):
    customer = create_test_user(db_session, "customer", "CUSTOMER")

    ticket = create_test_ticket(db_session, customer)

    assert ticket.id is not None
    assert ticket.created_by_id == customer.id
    assert ticket.status == "OPEN"


def test_customer_can_access_own_ticket(db_session):
    customer = create_test_user(db_session, "customer", "CUSTOMER")
    ticket = create_test_ticket(db_session, customer)

    result = ticket_service.get_ticket(db_session, ticket.id, customer)

    assert result.id == ticket.id


def test_customer_cannot_access_another_customer_ticket(db_session):
    customer = create_test_user(db_session, "customer", "CUSTOMER")
    another_customer = create_test_user(db_session, "another_customer", "CUSTOMER")
    ticket = create_test_ticket(db_session, another_customer)

    with pytest.raises(HTTPException) as exc:
        ticket_service.get_ticket(db_session, ticket.id, customer)

    assert exc.value.status_code == 403


def test_customer_only_sees_own_tickets(db_session):
    customer = create_test_user(db_session, "customer", "CUSTOMER")
    another_customer = create_test_user(db_session, "another_customer", "CUSTOMER")

    own_ticket = create_test_ticket(db_session, customer, "My ticket")
    create_test_ticket(db_session, another_customer, "Other ticket")

    result = ticket_service.get_tickets(db_session, customer)

    assert result.total == 1
    assert len(result.items) == 1
    assert result.items[0].id == own_ticket.id


@pytest.mark.parametrize("role", ["TECHNICIAN", "ADMIN"])
def test_staff_can_see_all_tickets(db_session, role):
    staff = create_test_user(db_session, f"staff_{role.lower()}", role)
    customer = create_test_user(db_session, "customer", "CUSTOMER")

    create_test_ticket(db_session, customer, "Ticket one")
    create_test_ticket(db_session, customer, "Ticket two")

    result = ticket_service.get_tickets(db_session, staff)

    assert result.total == 2
    assert len(result.items) == 2


def test_customer_cannot_update_ticket(db_session):
    customer = create_test_user(db_session, "customer", "CUSTOMER")
    ticket = create_test_ticket(db_session, customer)

    with pytest.raises(HTTPException) as exc:
        ticket_service.update_ticket(
            db_session,
            ticket.id,
            {"title": "Updated title"},
            customer,
        )

    assert exc.value.status_code == 403


def test_technician_can_update_ticket(db_session):
    technician = create_test_user(db_session, "technician", "TECHNICIAN")
    customer = create_test_user(db_session, "customer", "CUSTOMER")
    ticket = create_test_ticket(db_session, customer)

    ticket.assigned_to_id = technician.id
    db_session.commit()
    db_session.refresh(ticket)

    updated = ticket_service.update_ticket(
        db_session,
        ticket.id,
        {"status": "IN_PROGRESS"},
        technician,
    )

    assert updated.status == "IN_PROGRESS"


def test_technician_cannot_update_unassigned_ticket(db_session):
    technician = create_test_user(db_session, "technician", "TECHNICIAN")
    customer = create_test_user(db_session, "customer", "CUSTOMER")
    ticket = create_test_ticket(db_session, customer)

    with pytest.raises(HTTPException) as exc:
        ticket_service.update_ticket(
            db_session,
            ticket.id,
            {"status": "IN_PROGRESS"},
            technician,
        )

    assert exc.value.status_code == 403


@pytest.mark.parametrize(
    "field,value",
    [
        ("priority", "HIGH"),
        ("title", "Modified title"),
        ("assigned_to_id", None),
    ],
)
def test_technician_cannot_update_restricted_fields(db_session, field, value):
    technician = create_test_user(db_session, "technician", "TECHNICIAN")
    customer = create_test_user(db_session, "customer", "CUSTOMER")
    ticket = create_test_ticket(db_session, customer)

    ticket.assigned_to_id = technician.id
    db_session.commit()

    with pytest.raises(HTTPException) as exc:
        ticket_service.update_ticket(
            db_session,
            ticket.id,
            {field: value},
            technician,
        )

    assert exc.value.status_code == 403


@pytest.mark.parametrize("role", ["CUSTOMER", "ADMIN"])
def test_admin_cannot_assign_non_technician(db_session, role):
    admin = create_test_user(db_session, "admin", "ADMIN")
    customer = create_test_user(db_session, "customer", "CUSTOMER")
    assigned_user = create_test_user(db_session, f"assigned_{role.lower()}", role)
    ticket = create_test_ticket(db_session, customer)

    with pytest.raises(HTTPException) as exc:
        ticket_service.update_ticket(
            db_session,
            ticket.id,
            {"assigned_to_id": assigned_user.id},
            admin,
        )

    assert exc.value.status_code == 400


def test_admin_cannot_assign_inactive_technician(db_session):
    admin = create_test_user(db_session, "admin", "ADMIN")
    customer = create_test_user(db_session, "customer", "CUSTOMER")
    technician = create_test_user(db_session, "technician", "TECHNICIAN")
    ticket = create_test_ticket(db_session, customer)

    technician.is_active = False
    db_session.commit()

    with pytest.raises(HTTPException) as exc:
        ticket_service.update_ticket(
            db_session,
            ticket.id,
            {"assigned_to_id": technician.id},
            admin,
        )

    assert exc.value.status_code == 400


def test_admin_can_assign_active_technician(db_session):
    admin = create_test_user(db_session, "admin", "ADMIN")
    customer = create_test_user(db_session, "customer", "CUSTOMER")
    technician = create_test_user(db_session, "technician", "TECHNICIAN")
    ticket = create_test_ticket(db_session, customer)

    updated = ticket_service.update_ticket(
        db_session,
        ticket.id,
        {"assigned_to_id": technician.id},
        admin,
    )

    assert updated.assigned_to_id == technician.id


def test_technician_cannot_delete_ticket(db_session):
    technician = create_test_user(db_session, "technician", "TECHNICIAN")
    customer = create_test_user(db_session, "customer", "CUSTOMER")
    ticket = create_test_ticket(db_session, customer)

    with pytest.raises(HTTPException) as exc:
        ticket_service.delete_ticket(db_session, ticket.id, technician)

    assert exc.value.status_code == 403


def test_admin_can_delete_ticket(db_session):
    admin = create_test_user(db_session, "admin", "ADMIN")
    customer = create_test_user(db_session, "customer", "CUSTOMER")
    ticket = create_test_ticket(db_session, customer)

    ticket_service.delete_ticket(db_session, ticket.id, admin)

    assert ticket_repository.get_by_id(db_session, ticket.id) is None


def test_ticket_assignment_enqueues_notification(db_session, monkeypatch):
    admin = create_test_user(db_session, "admin", "ADMIN")
    technician = create_test_user(db_session, "technician", "TECHNICIAN")

    ticket = create_test_ticket(db_session, admin)

    calls = []

    monkeypatch.setattr(
        "app.services.ticket.send_email_task.delay",
        lambda **kwargs: calls.append(kwargs),
    )

    ticket_service.update_ticket(
        db=db_session,
        ticket_id=ticket.id,
        update_data={"assigned_to_id": technician.id},
        current_user=admin,
    )

    assert len(calls) == 1
    assert calls[0]["to_email"] == technician.email


def test_ticket_reassignment_to_same_technician_does_not_enqueue_notification(
    db_session, monkeypatch
):
    admin = create_test_user(db_session, "admin", "ADMIN")
    technician = create_test_user(db_session, "technician", "TECHNICIAN")
    ticket = create_test_ticket(db_session, admin)

    ticket.assigned_to_id = technician.id
    db_session.commit()

    calls = []

    monkeypatch.setattr(
        "app.services.ticket.send_email_task.delay",
        lambda **kwargs: calls.append(kwargs),
    )

    ticket_service.update_ticket(
        db=db_session,
        ticket_id=ticket.id,
        update_data={"assigned_to_id": technician.id},
        current_user=admin,
    )

    assert calls == []


def test_ticket_unassignment_does_not_enqueue_notification(db_session, monkeypatch):
    admin = create_test_user(db_session, "admin", "ADMIN")
    technician = create_test_user(db_session, "technician", "TECHNICIAN")
    ticket = create_test_ticket(db_session, admin)

    ticket.assigned_to_id = technician.id
    db_session.commit()

    calls = []

    monkeypatch.setattr(
        "app.services.ticket.send_email_task.delay",
        lambda **kwargs: calls.append(kwargs),
    )

    ticket_service.update_ticket(
        db=db_session,
        ticket_id=ticket.id,
        update_data={"assigned_to_id": None},
        current_user=admin,
    )

    assert calls == []


def test_get_nonexistent_ticket_returns_404(db_session):
    customer = create_test_user(db_session, "customer_missing", "CUSTOMER")

    with pytest.raises(HTTPException) as exc:
        ticket_service.get_ticket(db_session, uuid4(), customer)

    assert exc.value.status_code == 404
    assert exc.value.detail == "Ticket not found"


def test_admin_cannot_delete_nonexistent_ticket(db_session):
    admin = create_test_user(db_session, "admin_missing", "ADMIN")

    with pytest.raises(HTTPException) as exc:
        ticket_service.delete_ticket(db_session, uuid4(), admin)

    assert exc.value.status_code == 404
    assert exc.value.detail == "Ticket not found"
