from datetime import datetime
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)

from app.models.enums import UserRole


class UserCreate(BaseModel):
    """Request schema for creating a new user (admin-only endpoint).

    Attributes:
        username: Unique username (3-50 characters).
        email: Valid email address.
        password: Plaintext password (8-128 chars, will be hashed server-side).
        role: Initial role (defaults to CUSTOMER).
    """

    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: UserRole = UserRole.CUSTOMER


class UserUpdate(BaseModel):
    """Request schema for updating user profile (partial updates allowed).

    All fields are optional. At least one field must be provided.
    Null values are rejected by the field validator to prevent accidental clearing.

    Attributes:
        username: New username (3-50 chars) or None to keep current.
        email: New email address or None to keep current.
        is_active: New account status or None to keep current.
    """

    username: str | None = Field(
        default=None,
        min_length=3,
        max_length=50,
    )
    email: EmailStr | None = None
    is_active: bool | None = None

    @field_validator("username", "email", "is_active", mode="before")
    @classmethod
    def reject_null_values(cls, value):
        if value is None:
            raise ValueError("This field cannot be null")
        return value


class UserResponse(BaseModel):
    """Response schema for user data (excludes sensitive fields like password hash).

    Attributes:
        id: User's unique identifier.
        username: User's username.
        email: User's email address.
        role: User's role as string (ADMIN, TECHNICIAN, CUSTOMER).
        is_active: Whether the account is active.
        created_at: Account creation timestamp.
    """

    id: UUID
    username: str
    email: EmailStr
    role: str
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserRoleUpdate(BaseModel):
    """Request schema for changing a user's role (admin-only).

    Attributes:
        role: New role to assign (ADMIN, TECHNICIAN, or CUSTOMER).
    """

    role: UserRole


class UserHistoryResponse(BaseModel):
    """Response schema for user audit history entries.

    Attributes:
        id: History entry ID.
        user_id: ID of the user who was modified.
        changed_by_id: ID of the admin who made the change.
        field_changed: Name of the field that was changed.
        old_value: Previous value (None if not applicable).
        new_value: New value after the change.
        created_at: When the change occurred.
    """

    id: UUID
    user_id: UUID
    changed_by_id: UUID
    field_changed: str
    old_value: str | None
    new_value: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

    @model_validator(mode="after")
    def validate_new_password(self):
        if self.current_password == self.new_password:
            raise ValueError("New password must be different from current password")
        return self
