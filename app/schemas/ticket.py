from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import TicketPriority, TicketStatus


class TicketCreate(BaseModel):
    """Request schema for creating a new support ticket.

    Attributes:
        title: Brief summary of the issue (5-150 characters).
        description: Detailed description of the problem (min 10 characters).
        priority: Initial priority level (defaults to MEDIUM).
    """
    title: str = Field(min_length=5, max_length=150)
    description: str = Field(min_length=10)
    priority: TicketPriority = TicketPriority.MEDIUM


class TicketUpdate(BaseModel):
    """Request schema for updating a ticket (partial updates allowed).

    Role-based field restrictions apply:
    - ADMIN: Can update all fields
    - TECHNICIAN: Can only update status on assigned tickets
    - CUSTOMER: Cannot update tickets

    Attributes:
        title: New title (5-150 chars) or None.
        description: New description (min 10 chars) or None.
        status: New status (OPEN, IN_PROGRESS, PENDING, CLOSED) or None.
        priority: New priority (LOW, MEDIUM, HIGH, CRITICAL) or None.
        assigned_to_id: New assignee technician ID (admin only) or None to unassign.
    """
    title: str | None = Field(default=None, min_length=5, max_length=150)
    description: str | None = Field(default=None, min_length=10)
    status: TicketStatus | None = None
    priority: TicketPriority | None = None
    assigned_to_id: UUID | None = None


class TicketResponse(BaseModel):
    """Response schema for ticket data.

    Attributes:
        id: Ticket's unique identifier.
        title: Ticket title.
        description: Ticket description.
        status: Current status as string.
        priority: Current priority as string.
        created_by_id: ID of the user who created the ticket.
        assigned_to_id: ID of the assigned technician (None if unassigned).
        created_at: Creation timestamp.
        updated_at: Last update timestamp.
    """
    id: UUID
    title: str
    description: str
    status: str
    priority: str
    created_by_id: UUID
    assigned_to_id: UUID | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
