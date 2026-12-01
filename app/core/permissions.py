from collections.abc import Callable

from fastapi import Depends, HTTPException, status

from app.api.dependencies import get_current_user
from app.models import User
from app.models.enums import UserRole


def require_roles(*allowed_roles: UserRole) -> Callable:
    """FastAPI dependency factory for role-based access control.

    Creates a dependency that validates the current user has one of the
    allowed roles. Used as: `dependencies=[Depends(require_roles(UserRole.ADMIN))]`

    Args:
        *allowed_roles: One or more UserRole values that are permitted.

    Returns:
        A FastAPI dependency callable that returns the current user if authorized.

    Raises:
        HTTPException: 403 Forbidden if user's role not in allowed_roles.
    """
    def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action",
            )

        return current_user

    return role_checker
