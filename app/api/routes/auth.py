from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from redis.exceptions import RedisError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.config import settings
from app.core.permissions import require_roles
from app.core.rate_limit import (
    get_redis_client,
    register_login_attempt,
    reset_login_attempts,
)
from app.core.security import DUMMY_PASSWORD_HASH, create_access_token, verify_password
from app.db.dependencies import get_db
from app.models import User
from app.models.enums import UserRole
from app.schemas import Token, UserResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=Token)
def login(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else "unknown"

    redis_client = get_redis_client()

    try:
        attempts = register_login_attempt(redis_client, client_ip)

        if attempts > settings.login_max_attempts:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many login attempts. Try again later.",
            )
    except RedisError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service temporarily unavailable",
        )

    user = db.scalar(select(User).where(User.username == form_data.username))

    hashed_password = user.hashed_password if user is not None else DUMMY_PASSWORD_HASH

    password_valid = verify_password(
        form_data.password,
        hashed_password,
    )

    if user is None or not password_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        reset_login_attempts(redis_client, client_ip)
    except RedisError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service temporarily unavailable",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user",
        )

    access_token = create_access_token(
        subject=str(user.id),
        token_version=user.token_version,
    )

    return Token(
        access_token=access_token,
        token_type="bearer",
    )


@router.get("/me", response_model=UserResponse)
def read_current_user(
    current_user: User = Depends(get_current_user),
):
    """Get the current authenticated user's profile.

    Requires valid Bearer token in Authorization header.

    Args:
        current_user: Injected authenticated user.

    Returns:
        UserResponse with profile data (no password hash).
    """
    return current_user


@router.get(
    "/admin-check",
    dependencies=[Depends(require_roles(UserRole.ADMIN))],
)
def admin_check():
    """Verify admin access (returns 200 if user is admin, 403 otherwise).

    Protected by require_roles(UserRole.ADMIN) dependency.

    Returns:
        Success message if authorized.
    """
    return {"message": "You have administrator permissions"}
