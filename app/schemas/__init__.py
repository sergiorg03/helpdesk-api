from app.schemas.comment import CommentCreate, CommentResponse
from app.schemas.pagination import PaginatedResponse
from app.schemas.ticket import TicketCreate, TicketResponse, TicketUpdate

# Convenience exports for type annotations
from app.schemas.ticket import TicketCreate as TicketCreateSchema
from app.schemas.ticket_history import TicketHistoryResponse
from app.schemas.token import Token
from app.schemas.user import (
    UserCreate,
    UserHistoryResponse,
    UserResponse,
    UserRoleUpdate,
    UserUpdate,
)
from app.schemas.user import (
    UserCreate as UserCreateSchema,
)

__all__ = [
    "CommentCreate",
    "CommentResponse",
    "PaginatedResponse",
    "TicketCreate",
    "TicketCreateSchema",
    "TicketHistoryResponse",
    "TicketResponse",
    "TicketUpdate",
    "Token",
    "UserCreate",
    "UserCreateSchema",
    "UserHistoryResponse",
    "UserResponse",
    "UserRoleUpdate",
    "UserUpdate",
]
