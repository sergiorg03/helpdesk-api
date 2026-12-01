from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import TicketHistory


def get_by_ticket(
    db: Session,
    ticket_id: UUID,
) -> list[TicketHistory]:
    """Retrieve all history entries for a ticket, ordered chronologically.

    Args:
        db: Database session.
        ticket_id: UUID of the ticket whose history to retrieve.

    Returns:
        List of TicketHistory objects ordered by creation time (oldest first).
    """
    statement = (
        select(TicketHistory)
        .where(TicketHistory.ticket_id == ticket_id)
        .order_by(TicketHistory.created_at.asc())
    )

    return list(db.scalars(statement).all())


def create(
    db: Session,
    history_entry: TicketHistory,
) -> TicketHistory:
    """Persist a new ticket history entry to the database.

    Args:
        db: Database session.
        history_entry: TicketHistory object to persist (should not have an ID set).

    Returns:
        The persisted TicketHistory object with generated ID and timestamp.
    """
    db.add(history_entry)
    db.flush()
    db.refresh(history_entry)

    return history_entry
