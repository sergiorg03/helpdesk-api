from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.permissions import require_roles
from app.db.dependencies import get_db
from app.models import User
from app.models.enums import UserRole
from app.schemas import (
    UserCreate,
    UserHistoryResponse,
    UserResponse,
    UserRoleUpdate,
    UserUpdate,
)
from app.schemas.user import PasswordChange
from app.services import user as user_service

router = APIRouter(
    prefix="/users",
    tags=["Users"],
)


@router.get(
    "/",
    response_model=list[UserResponse],
    dependencies=[Depends(require_roles(UserRole.ADMIN))],
)
def list_users(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all users (admin only).

    Args:
        skip: Pagination offset.
        limit: Maximum results (1-100).
        db: Database session.
        current_user: Authenticated admin user.

    Returns:
        List of UserResponse objects.
    """
    return user_service.get_users(
        db,
        current_user=current_user,
        skip=skip,
        limit=limit,
    )


@router.get("/{user_id}", response_model=UserResponse)
def get_user(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a user by ID (own profile or admin).

    Users can access their own profile. Admins can access any profile.

    Args:
        user_id: UUID of the user to retrieve.
        db: Database session.
        current_user: Authenticated user.

    Returns:
        UserResponse object.

    Raises:
        HTTPException: 404 if not found, 403 if unauthorized.
    """
    return user_service.get_user(db, user_id, current_user)


@router.patch("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: UUID,
    user_data: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update a user profile with authorization checks.

    Enforces:
    - Only ADMIN can change is_active status
    - Admins cannot deactivate themselves
    - Cannot deactivate last active admin
    - Username/email uniqueness

    Args:
        user_id: UUID of the user to update.
        user_data: Partial update data.
        db: Database session.
        current_user: Authenticated user.

    Returns:
        Updated UserResponse.

    Raises:
        HTTPException: 403/400/409 for various violations.
    """
    return user_service.update_user(
        db,
        user_id,
        user_data,
        current_user,
    )


@router.patch(
    "/{user_id}/role",
    response_model=UserResponse,
)
def update_user_role(
    user_id: UUID,
    role_data: UserRoleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Change a user's role (admin only).

    Enforces:
    - Only ADMIN can change roles
    - Admins cannot change their own role
    - Cannot remove ADMIN from last active admin

    Args:
        user_id: UUID of the user whose role to change.
        role_data: New role to assign.
        db: Database session.
        current_user: Authenticated admin user.

    Returns:
        Updated UserResponse.

    Raises:
        HTTPException: 403 if not admin, 404 if not found,
                       400 for invalid operations.
    """
    return user_service.update_user_role(
        db,
        user_id,
        role_data,
        current_user,
    )


@router.get(
    "/{user_id}/history",
    response_model=list[UserHistoryResponse],
)
def get_user_history(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get audit history for a user (own history or admin).

    Args:
        user_id: UUID of the user whose history to retrieve.
        db: Database session.
        current_user: Authenticated user.

    Returns:
        List of UserHistoryResponse objects.
    """
    return user_service.get_user_history(
        db,
        user_id=user_id,
        current_user=current_user,
    )


@router.post(
    "/",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles(UserRole.ADMIN))],
)
def create_user(
    user_data: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new user (admin only).

    Validates uniqueness and hashes password before storing.

    Args:
        user_data: Validated user creation data.
        db: Database session.
        current_user: Authenticated admin user.

    Returns:
        Created UserResponse.

    Raises:
        HTTPException: 409 if username/email exists.
    """
    return user_service.create_user(
        db,
        user_data=user_data,
        current_user=current_user,
    )


@router.post(
    "/me/change-password",
    status_code=status.HTTP_204_NO_CONTENT,
)
def change_password(
    password_data: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Change the authenticated user's password."""
    user_service.change_password(
        db=db,
        current_user=current_user,
        current_password=password_data.current_password,
        new_password=password_data.new_password,
    )
