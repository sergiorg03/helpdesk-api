from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import verify_password, create_access_token
from app.core.permissions import require_roles
from app.db.dependencies import get_db
from app.models import User
from app.models.enums import UserRole
from app.schemas import Token

from app.api.dependencies import get_current_user
from app.schemas import UserResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """Authenticate user and return JWT access token.

    Accepts form data with username and password (OAuth2 password flow).
    Returns Bearer token for subsequent authenticated requests.

    Args:
        form_data: Username/password from request body.
        db: Database session.

    Returns:
        Token with access_token and token_type.

    Raises:
        HTTPException: 401 for invalid credentials, 403 for inactive user.
    """
    user = db.scalar(select(User).where(User.username == form_data.username))

    if user is None or not verify_password(
        form_data.password,
        user.hashed_password,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user",
        )

    access_token = create_access_token(subject=str(user.id))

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
