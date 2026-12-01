from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.dependencies import get_db
from app.models import User
from app.schemas import TicketHistoryResponse
from app.services import ticket_history as history_service

router = APIRouter(tags=["Ticket History"])


@router.get(
    "/tickets/{ticket_id}/history",
    response_model=list[TicketHistoryResponse],
)
def get_ticket_history(
    ticket_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get audit history for a ticket (requires ticket access).

    Returns all tracked field changes (status, priority, assignee) with
    old/new values and who made the change.

    Args:
        ticket_id: UUID of the ticket.
        db: Database session.
        current_user: Authenticated user.

    Returns:
        List of TicketHistoryResponse objects (chronological order).
    """
    return history_service.get_ticket_history(
        db,
        ticket_id,
        current_user,
    )
