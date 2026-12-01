import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models import User


class UserHistory(Base):
    """Audit log for user account changes (role, status, username, email).

    Tracks modifications to user accounts for security auditing and accountability.
    Uses RESTRICT on foreign keys to prevent deletion of users with history records.

    Attributes:
        id: Unique identifier (UUID v4).
        user_id: Foreign key to the user whose account was modified (RESTRICT delete).
        changed_by_id: Foreign key to the admin who made the change (RESTRICT delete).
        field_changed: Name of the field that was modified (role, is_active, username, email).
        old_value: Previous value (nullable).
        new_value: New value after the change.
        created_at: Timestamp when the change occurred (UTC, server-generated).
    """

    __tablename__ = "user_history"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )

    changed_by_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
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
    user: Mapped["User"] = relationship(
        back_populates="user_history",
        foreign_keys=[user_id],
    )

    changed_by: Mapped["User"] = relationship(
        back_populates="user_history_changes",
        foreign_keys=[changed_by_id],
    )
