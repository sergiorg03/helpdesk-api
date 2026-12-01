from __future__ import annotations
from typing import TYPE_CHECKING
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models import User, Ticket


class TicketHistory(Base):
    """Audit log for ticket field changes (status, priority, assignment).

    Tracks every modification to tracked ticket fields for audit trail and
    accountability. Created automatically by the ticket service when fields change.

    Attributes:
        id: Unique identifier (UUID v4).
        ticket_id: Foreign key to the ticket (CASCADE delete).
        changed_by_id: Foreign key to the user who made the change.
        field_changed: Name of the field that was modified (status, priority, assigned_to_id).
        old_value: Previous value (nullable for initial assignments).
        new_value: New value after the change ("UNASSIGNED" for cleared assignments).
        created_at: Timestamp when the change occurred (UTC, server-generated).
    """

    __tablename__ = "ticket_history"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    ticket_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("tickets.id", ondelete="CASCADE"),
        nullable=False,
    )

    changed_by_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False,
    )

    field_changed: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    old_value: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    new_value: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    # Relationships
    ticket: Mapped["Ticket"] = relationship(
        back_populates="history",
    )

    changed_by: Mapped["User"] = relationship(
        back_populates="ticket_history",
    )
