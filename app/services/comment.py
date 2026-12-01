from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models import Comment, User
from app.models.enums import UserRole
from app.repositories import comment as comment_repository
from app.services import ticket as ticket_service


def create_comment(
    db: Session,
    ticket_id: UUID,
    content: str,
    current_user: User,
) -> Comment:
    """Add a comment to a ticket (requires ticket access).

    Users can comment on tickets they have access to (own tickets for customers,
    any ticket for admins/technicians).

    Args:
        db: Database session.
        ticket_id: UUID of the ticket to comment on.
        content: Comment text content.
        current_user: Authenticated user making the comment.

    Returns:
        Created Comment object.

    Raises:
        HTTPException: 403 if no access to ticket, 404 if ticket not found.
    """
    ticket = ticket_service.get_ticket(
        db=db,
        ticket_id=ticket_id,
        current_user=current_user,
    )

    comment = Comment(
        content=content,
        ticket_id=ticket.id,
        user_id=current_user.id,
    )

    comment_repository.create(db, comment)
    db.commit()
    db.refresh(comment)

    return comment


def get_comments(
    db: Session,
    ticket_id: UUID,
    current_user: User,
    skip: int = 0,
    limit: int = 100,
) -> list[Comment]:
    """Retrieve paginated comments for a ticket (requires ticket access).

    Args:
        db: Database session.
        ticket_id: UUID of the ticket whose comments to retrieve.
        current_user: Authenticated user making the request.
        skip: Number of records to skip.
        limit: Maximum number of records to return.

    Returns:
        List of Comment objects ordered chronologically (oldest first).

    Raises:
        HTTPException: 403 if no access to ticket, 404 if ticket not found.
    """
    # Verify ticket exists and user has access
    ticket_service.get_ticket(
        db=db,
        ticket_id=ticket_id,
        current_user=current_user,
    )

    return comment_repository.get_by_ticket(
        db=db,
        ticket_id=ticket_id,
        skip=skip,
        limit=limit,
    )


def delete_comment(
    db: Session,
    comment_id: UUID,
    current_user: User,
) -> None:
    """Delete a comment (author or admin only).

    Args:
        db: Database session.
        comment_id: UUID of the comment to delete.
        current_user: Authenticated user making the request.

    Raises:
        HTTPException: 404 if comment not found, 403 if not author or admin.
    """
    comment = comment_repository.get_by_id(db, comment_id)

    if comment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Comment not found",
        )

    if current_user.role != UserRole.ADMIN and comment.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to delete this comment",
        )

    comment_repository.delete(db, comment)
    db.commit()
