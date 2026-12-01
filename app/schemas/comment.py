from uuid import UUID
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CommentCreate(BaseModel):
    """Request schema for adding a comment to a ticket.

    Attributes:
        content: Comment text (minimum 1 character).
    """
    content: str = Field(min_length=1)


class CommentResponse(BaseModel):
    """Response schema for comment data.

    Attributes:
        id: Comment's unique identifier.
        content: Comment text content.
        ticket_id: ID of the associated ticket.
        user_id: ID of the user who authored the comment.
        created_at: Creation timestamp.
    """
    id: UUID
    content: str
    ticket_id: UUID
    user_id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
