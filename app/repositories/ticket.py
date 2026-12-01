from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Ticket


def get_by_id(db: Session, ticket_id: UUID) -> Ticket | None:
    """Retrieve a ticket by its unique ID.

    Args:
        db: Database session.
        ticket_id: UUID of the ticket to retrieve.

    Returns:
        Ticket object if found, None otherwise.
    """
    return db.get(Ticket, ticket_id)


def get_all(
    db: Session,
    skip: int = 0,
    limit: int = 100,
) -> list[Ticket]:
    """Retrieve a paginated list of all tickets, ordered by creation date (newest first).

    Args:
        db: Database session.
        skip: Number of records to skip (for pagination).
        limit: Maximum number of records to return.

    Returns:
        List of Ticket objects.
    """
    statement = (
        select(Ticket).order_by(Ticket.created_at.desc()).offset(skip).limit(limit)
    )

    return list(db.scalars(statement).all())


def create(db: Session, ticket: Ticket) -> Ticket:
    """Persist a new ticket to the database.

    Args:
        db: Database session.
        ticket: Ticket object to persist (should not have an ID set).

    Returns:
        The persisted Ticket object with generated ID and timestamps.
    """
    db.add(ticket)
    db.flush()
    db.refresh(ticket)
    return ticket


def update(
    db: Session,
    ticket: Ticket,
    update_data: dict,
) -> Ticket:
    """Update a ticket's attributes with the provided data.

    Args:
        db: Database session.
        ticket: Existing Ticket object to update.
        update_data: Dictionary of field names and new values.

    Returns:
        The updated Ticket object.
    """
    for field, value in update_data.items():
        setattr(ticket, field, value)

    db.flush()
    db.refresh(ticket)
    return ticket


def delete(db: Session, ticket: Ticket) -> None:
    """Delete a ticket from the database.

    Cascades to comments and history due to ORM cascade configuration.

    Args:
        db: Database session.
        ticket: Ticket object to delete.
    """
    db.delete(ticket)
    db.flush()
