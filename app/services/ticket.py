from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models import Ticket, TicketHistory, User
from app.models.enums import UserRole
from app.repositories import (
    ticket as ticket_repository,
)
from app.repositories import (
    ticket_history as history_repository,
)
from app.repositories import (
    user as user_repository,
)
from app.tasks.notifications import send_email_task


def create_ticket(
    db: Session,
    ticket_data: dict,
    current_user: User,
) -> Ticket:
    """Create a new support ticket for the authenticated user.

    Args:
        db: Database session.
        ticket_data: Dictionary with title, description, priority.
        current_user: Authenticated user creating the ticket.

    Returns:
        Created Ticket object.
    """
    ticket = Ticket(
        **ticket_data,
        created_by_id=current_user.id,
    )

    ticket_repository.create(db, ticket)
    db.commit()
    db.refresh(ticket)

    return ticket


def get_ticket(
    db: Session,
    ticket_id: UUID,
    current_user: User,
) -> Ticket:
    """Retrieve a ticket by ID with authorization checks.

    Customers can only access their own tickets. Admins and technicians
    can access any ticket.

    Args:
        db: Database session.
        ticket_id: UUID of the ticket to retrieve.
        current_user: Authenticated user making the request.

    Returns:
        Ticket object.

    Raises:
        HTTPException: 404 if not found, 403 if unauthorized.
    """
    ticket = ticket_repository.get_by_id(db, ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        )

    if (
        current_user.role == UserRole.CUSTOMER
        and ticket.created_by_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this ticket",
        )

    return ticket


def get_tickets(
    db: Session,
    current_user: User,
    skip: int = 0,
    limit: int = 100,
    status: str | None = None,
    priority: str | None = None,
    assignee_id: UUID | None = None,
    sort_order: str = "desc",
    search: str | None = None,
) -> list[Ticket]:
    """Retrieve filtered and paginated tickets with role-based visibility."""
    from sqlalchemy import or_, select

    statement = select(Ticket)

    # Customers can only access tickets they created.
    if current_user.role == UserRole.CUSTOMER:
        statement = statement.where(Ticket.created_by_id == current_user.id)

    if status is not None:
        statement = statement.where(Ticket.status == status)

    if priority is not None:
        statement = statement.where(Ticket.priority == priority)

    if assignee_id is not None:
        statement = statement.where(Ticket.assigned_to_id == assignee_id)

    if search and search.strip():
        search_term = f"%{search.strip()}%"
        statement = statement.where(
            or_(
                Ticket.title.ilike(search_term),
                Ticket.description.ilike(search_term),
            )
        )

    # Apply deterministic ordering.
    if sort_order == "asc":
        statement = statement.order_by(
            Ticket.created_at.asc(),
            Ticket.id.asc(),
        )
    else:
        statement = statement.order_by(
            Ticket.created_at.desc(),
            Ticket.id.asc(),
        )

    statement = statement.offset(skip).limit(limit)

    return list(db.scalars(statement).all())


def update_ticket(
    db: Session,
    ticket_id: UUID,
    update_data: dict,
    current_user: User,
) -> Ticket:
    """Update a ticket with role-based field permissions and audit logging.

    Permission matrix:
    - ADMIN: Can update status, priority, assigned_to_id, title, description
    - TECHNICIAN: Can only update status on their assigned tickets
    - CUSTOMER: Cannot update tickets

    Tracked fields (status, priority, assigned_to_id) create audit history entries.
    Assigning a new technician triggers an async email notification.

    Args:
        db: Database session.
        ticket_id: UUID of the ticket to update.
        update_data: Dictionary of fields to update.
        current_user: Authenticated user making the request.

    Returns:
        Updated Ticket object.

    Raises:
        HTTPException: 403 for permission violations, 400 for invalid assignee.
    """
    ticket = get_ticket(db, ticket_id, current_user)

    is_admin = current_user.role == UserRole.ADMIN
    is_technician = current_user.role == UserRole.TECHNICIAN
    assigned_technician = None

    if not is_admin and not is_technician:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot update tickets",
        )

    allowed_fields = (
        {"status", "priority", "assigned_to_id", "title", "description"}
        if is_admin
        else {"status"}
    )

    if not update_data or not set(update_data).issubset(allowed_fields):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot update these fields",
        )

    if is_technician and ticket.assigned_to_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Technicians can only update their assigned tickets",
        )

    if "assigned_to_id" in update_data:
        assigned_to_id = update_data["assigned_to_id"]

        if assigned_to_id is not None:
            assigned_user = user_repository.get_by_id(db, assigned_to_id)

            if (
                assigned_user is None
                or assigned_user.role != UserRole.TECHNICIAN
                or not assigned_user.is_active
            ):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Assigned user must be an active technician",
                )

            if ticket.assigned_to_id != assigned_to_id:
                assigned_technician = assigned_user

    tracked_fields = {"status", "priority", "assigned_to_id"}

    for field, new_value in update_data.items():
        old_value = getattr(ticket, field)

        if field in tracked_fields and old_value != new_value:
            history_entry = TicketHistory(
                ticket_id=ticket.id,
                changed_by_id=current_user.id,
                field_changed=field,
                old_value=str(old_value) if old_value is not None else None,
                new_value=str(new_value) if new_value is not None else "UNASSIGNED",
            )

            history_repository.create(db, history_entry)

        setattr(ticket, field, new_value)

    db.commit()
    db.refresh(ticket)

    if assigned_technician is not None:
        send_email_task.delay(
            to_email=assigned_technician.email,
            subject=f"New ticket assigned: {ticket.title}",
            body=(
                f"Hello {assigned_technician.username},\n\n"
                f"You have been assigned a new support ticket.\n\n"
                f"Ticket: {ticket.title}\n"
                f"Ticket ID: {ticket.id}\n"
            ),
        )

    return ticket


def delete_ticket(
    db: Session,
    ticket_id: UUID,
    current_user: User,
) -> None:
    """Delete a ticket (admin only).

    Cascades to comments and history due to ORM cascade configuration.

    Args:
        db: Database session.
        ticket_id: UUID of the ticket to delete.
        current_user: Authenticated user making the request.

    Raises:
        HTTPException: 403 if not admin, 404 if ticket not found.
    """
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators can delete tickets",
        )

    ticket = ticket_repository.get_by_id(db, ticket_id)

    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        )

    ticket_repository.delete(db, ticket)
    db.commit()
