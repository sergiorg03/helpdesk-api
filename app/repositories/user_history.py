from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import UserHistory


def get_by_user(db: Session, user_id: UUID) -> list[UserHistory]:
    """Retrieve all history entries for a user, ordered chronologically.

    Args:
        db: Database session.
        user_id: UUID of the user whose history to retrieve.

    Returns:
        List of UserHistory objects ordered by creation time (oldest first).
    """
    statement = (
        select(UserHistory)
        .where(UserHistory.user_id == user_id)
        .order_by(UserHistory.created_at.asc())
    )
    return list(db.scalars(statement).all())


def create(db: Session, history_entry: UserHistory) -> UserHistory:
    """Persist a new user history entry to the database.

    Args:
        db: Database session.
        history_entry: UserHistory object to persist (should not have an ID set).

    Returns:
        The persisted UserHistory object with generated ID and timestamp.
    """
    db.add(history_entry)
    db.flush()
    db.refresh(history_entry)
    return history_entry
