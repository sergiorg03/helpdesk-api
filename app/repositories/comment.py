from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Comment


def get_by_id(db: Session, comment_id: UUID) -> Comment | None:
    """Retrieve a comment by its unique ID.

    Args:
        db: Database session.
        comment_id: UUID of the comment to retrieve.

    Returns:
        Comment object if found, None otherwise.
    """
    return db.get(Comment, comment_id)


def get_by_ticket(
    db: Session,
    ticket_id: UUID,
    skip: int = 0,
    limit: int = 100,
) -> list[Comment]:
    """Retrieve paginated comments for a specific ticket, ordered chronologically.

    Args:
        db: Database session.
        ticket_id: UUID of the ticket whose comments to retrieve.
        skip: Number of records to skip (for pagination).
        limit: Maximum number of records to return.

    Returns:
        List of Comment objects ordered by creation time (oldest first).
    """
    statement = (
        select(Comment)
        .where(Comment.ticket_id == ticket_id)
        .order_by(Comment.created_at.asc())
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(statement).all())


def create(db: Session, comment: Comment) -> Comment:
    """Persist a new comment to the database.

    Args:
        db: Database session.
        comment: Comment object to persist (should not have an ID set).

    Returns:
        The persisted Comment object with generated ID and timestamp.
    """
    db.add(comment)
    db.flush()
    db.refresh(comment)
    return comment


def delete(db: Session, comment: Comment) -> None:
    """Delete a comment from the database.

    Args:
        db: Database session.
        comment: Comment object to delete.
    """
    db.delete(comment)
    db.flush()
