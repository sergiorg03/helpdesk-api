from typing import cast
from unittest.mock import MagicMock
from uuid import uuid4

from sqlalchemy.dialects import postgresql

from app.models import Ticket, User
from app.models.enums import UserRole
from app.services import ticket as ticket_service


def make_user(user_id, role: UserRole) -> User:
    user = MagicMock(spec=User)
    user.id = user_id
    user.role = role
    return cast(User, user)


def test_get_tickets_customer_filters_and_orders_ascending():
    db = MagicMock()
    customer_id = uuid4()
    assignee_id = uuid4()
    expected_tickets = [MagicMock(spec=Ticket)]

    db.scalars.return_value.all.return_value = expected_tickets

    result = ticket_service.get_tickets(
        db=db,
        current_user=make_user(customer_id, UserRole.CUSTOMER),
        skip=10,
        limit=20,
        status="OPEN",
        priority="HIGH",
        assignee_id=assignee_id,
        sort_order="asc",
    )

    statement = db.scalars.call_args.args[0]
    compiled = statement.compile(dialect=postgresql.dialect())
    sql = str(compiled).lower()

    assert result == expected_tickets
    assert "tickets.created_by_id" in sql
    assert "tickets.status" in sql
    assert "tickets.priority" in sql
    assert "tickets.assigned_to_id" in sql
    assert "order by tickets.created_at asc" in sql
    assert "tickets.id asc" in sql
    assert compiled.params["status_1"] == "OPEN"
    assert compiled.params["priority_1"] == "HIGH"
    assert compiled.params["assigned_to_id_1"] == assignee_id


def test_get_tickets_admin_without_filters_orders_descending():
    db = MagicMock()
    expected_tickets = [MagicMock(spec=Ticket)]

    admin = MagicMock(spec=User)
    admin.id = uuid4()
    admin.role = UserRole.ADMIN

    db.scalars.return_value.all.return_value = expected_tickets

    result = ticket_service.get_tickets(
        db=db,
        current_user=make_user(uuid4(), UserRole.ADMIN),
    )

    statement = db.scalars.call_args.args[0]
    sql = str(statement.compile(dialect=postgresql.dialect())).lower()

    assert result == expected_tickets
    assert "where" not in sql
    assert "order by tickets.created_at desc" in sql
    assert "tickets.id asc" in sql


def test_get_tickets_technician_filters_by_status():
    db = MagicMock()
    expected_tickets = []

    db.scalars.return_value.all.return_value = expected_tickets

    result = ticket_service.get_tickets(
        db=db,
        current_user=make_user(uuid4(), UserRole.TECHNICIAN),
        status="IN_PROGRESS",
    )

    statement = db.scalars.call_args.args[0]
    compiled = statement.compile(dialect=postgresql.dialect())

    assert result == expected_tickets
    where_clause = str(compiled).lower().split("where", 1)[1].split("order by", 1)[0]

    assert "tickets.created_by_id" not in where_clause
    assert compiled.params["status_1"] == "IN_PROGRESS"


def test_get_tickets_customer_without_optional_filters():
    db = MagicMock()
    customer_id = uuid4()

    db.scalars.return_value.all.return_value = []

    result = ticket_service.get_tickets(
        db=db,
        current_user=make_user(customer_id, UserRole.CUSTOMER),
    )

    statement = db.scalars.call_args.args[0]
    compiled = statement.compile(dialect=postgresql.dialect())
    sql = str(compiled).lower()

    assert result == []
    assert "tickets.created_by_id" in sql

    where_clause = sql.split("where", 1)[1].split("order by", 1)[0]

    assert "tickets.status" not in where_clause
    assert "tickets.priority" not in where_clause
    assert "tickets.assigned_to_id" not in where_clause


def test_get_tickets_searches_in_title_and_description():
    db = MagicMock()
    expected_tickets = [MagicMock(spec=Ticket)]
    customer_id = uuid4()

    db.scalars.return_value.all.return_value = expected_tickets

    result = ticket_service.get_tickets(
        db=db,
        current_user=make_user(customer_id, UserRole.CUSTOMER),
        search="  impresora  ",
    )

    statement = db.scalars.call_args.args[0]
    compiled = statement.compile(dialect=postgresql.dialect())
    sql = str(compiled).lower()

    assert result == expected_tickets
    assert "tickets.created_by_id" in sql
    assert "tickets.title ilike" in sql
    assert "tickets.description ilike" in sql
    assert "%impresora%" in compiled.params.values()
