from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class TicketHistoryResponse(BaseModel):
    """Response schema for ticket audit history entries.

    Attributes:
        id: History entry ID.
        ticket_id: ID of the ticket that was modified.
        changed_by_id: ID of the user who made the change.
        field_changed: Name of the field that was changed (status, priority, assigned_to_id).
        old_value: Previous value (None for initial assignments).
        new_value: New value after the change ("UNASSIGNED" for cleared assignments).
        created_at: When the change occurred.
    """
    id: UUID
    ticket_id: UUID
    changed_by_id: UUID
    field_changed: str
    old_value: str | None
    new_value: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
