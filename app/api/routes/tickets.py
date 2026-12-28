from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.dependencies import get_db
from app.models import User
from app.schemas.pagination import PaginatedResponse
from app.schemas.ticket import TicketCreate, TicketResponse, TicketUpdate
from app.services import ticket as ticket_service

router = APIRouter(prefix="/tickets", tags=["Tickets"])

TicketStatus = Literal["OPEN", "IN_PROGRESS", "PENDING", "CLOSED"]
TicketPriority = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
SortOrder = Literal["asc", "desc"]


@router.post(
    "/",
    response_model=TicketResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_ticket(
    ticket_data: TicketCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new support ticket.

    Authenticated users (any role) can create tickets. The ticket is
    automatically associated with the current user as the creator.

    Args:
        ticket_data: Validated ticket creation data.
        db: Database session.
        current_user: Authenticated user creating the ticket.

    Returns:
        Created TicketResponse.
    """
    return ticket_service.create_ticket(
        db=db,
        ticket_data=ticket_data.model_dump(),
        current_user=current_user,
    )


@router.get("/", response_model=PaginatedResponse[TicketResponse])
def get_tickets(
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
    status_filter: Annotated[TicketStatus | None, Query(alias="status")] = None,
    priority_filter: Annotated[TicketPriority | None, Query(alias="priority")] = None,
    assignee_id: Annotated[UUID | None, Query()] = None,
    sort_order: Annotated[SortOrder, Query()] = "desc",
    search: Annotated[str | None, Query(min_length=1, max_length=150)] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve filtered and paginated tickets with role-based visibility.

    Returns a paginated response with metadata including total count,
    total pages, and navigation flags.
    """
    return ticket_service.get_tickets(
        db=db,
        current_user=current_user,
        skip=skip,
        limit=limit,
        status=status_filter,
        priority=priority_filter,
        assignee_id=assignee_id,
        sort_order=sort_order,
        search=search,
    )


@router.get("/{ticket_id}", response_model=TicketResponse)
def get_ticket(
    ticket_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve a specific ticket by ID.

    Customers can only access their own tickets. Admins/technicians
    can access any ticket.

    Args:
        ticket_id: UUID of the ticket to retrieve.
        db: Database session.
        current_user: Authenticated user.

    Returns:
        TicketResponse object.

    Raises:
        HTTPException: 404 if not found, 403 if unauthorized.
    """
    return ticket_service.get_ticket(
        db=db,
        ticket_id=ticket_id,
        current_user=current_user,
    )


@router.patch("/{ticket_id}", response_model=TicketResponse)
def update_ticket(
    ticket_id: UUID,
    ticket_data: TicketUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update a ticket with role-based field permissions.

    - ADMIN: Can update status, priority, assignee, title, description
    - TECHNICIAN: Can only update status on their assigned tickets
    - CUSTOMER: Cannot update tickets

    Tracked field changes (status, priority, assignee) create audit history.
    New assignee receives email notification (async via Celery).

    Args:
        ticket_id: UUID of the ticket to update.
        ticket_data: Partial update data (validated by TicketUpdate schema).
        db: Database session.
        current_user: Authenticated user.

    Returns:
        Updated TicketResponse.

    Raises:
        HTTPException: 403 for permission violations, 400 for invalid assignee.
    """
    return ticket_service.update_ticket(
        db=db,
        ticket_id=ticket_id,
        update_data=ticket_data.model_dump(exclude_unset=True),
        current_user=current_user,
    )


@router.delete(
    "/{ticket_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_ticket(
    ticket_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a ticket (admin only).

    Cascades to comments and history due to ORM configuration.

    Args:
        ticket_id: UUID of the ticket to delete.
        db: Database session.
        current_user: Authenticated user.

    Raises:
        HTTPException: 403 if not admin, 404 if not found.
    """
    ticket_service.delete_ticket(
        db=db,
        ticket_id=ticket_id,
        current_user=current_user,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
