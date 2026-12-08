from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Integer, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models import Comment, Ticket, TicketHistory, UserHistory


class User(Base):
    """User model representing application users (customers, technicians, admins).

    Attributes:
        id: Unique identifier (UUID v4).
        username: Unique username for login (max 50 chars).
        email: Unique email address (max 255 chars).
        hashed_password: Argon2-hashed password (never stored in plaintext).
        role: User role - ADMIN, TECHNICIAN, or CUSTOMER.
        is_active: Whether the account is active (inactive users cannot log in).
        created_at: Timestamp when the user was created (UTC, server-generated).
    """

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    username: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
    )

    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    token_version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    # Relationships
    created_tickets: Mapped[list[Ticket]] = relationship(
        back_populates="created_by",
        foreign_keys="Ticket.created_by_id",
    )

    assigned_tickets: Mapped[list[Ticket]] = relationship(
        back_populates="assigned_to",
        foreign_keys="Ticket.assigned_to_id",
    )

    comments: Mapped[list[Comment]] = relationship(
        back_populates="user",
    )

    ticket_history: Mapped[list[TicketHistory]] = relationship(
        back_populates="changed_by",
    )

    user_history: Mapped[list[UserHistory]] = relationship(
        back_populates="user",
        foreign_keys="UserHistory.user_id",
    )

    user_history_changes: Mapped[list[UserHistory]] = relationship(
        back_populates="changed_by",
        foreign_keys="UserHistory.changed_by_id",
    )
