from uuid import UUID

from sqlalchemy.orm import Session

from app.models import TicketHistory, User
from app.repositories import ticket_history as history_repository
from app.services import ticket as ticket_service


def get_ticket_history(
    db: Session,
    ticket_id: UUID,
    current_user: User,
) -> list[TicketHistory]:
    """Retrieve audit history for a ticket (requires ticket access).

    Delegates authorization to ticket_service.get_ticket() which enforces:
    - Customers can only view their own tickets
    - Admins/technicians can view any ticket

    Args:
        db: Database session.
        ticket_id: UUID of the ticket whose history to retrieve.
        current_user: Authenticated user making the request.

    Returns:
        List of TicketHistory objects ordered chronologically.

    Raises:
        HTTPException: 403 if no access, 404 if ticket not found.
    """
    # Verify ticket exists and user has access
    ticket_service.get_ticket(db, ticket_id, current_user)

    return history_repository.get_by_ticket(db, ticket_id)
