import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.models import PasswordResetToken, User


def create_password_reset_token(
    db: Session,
    user: User,
) -> str:
    """Create a single-use password reset token."""

    now = datetime.now(UTC)

    db.execute(delete(PasswordResetToken).where(PasswordResetToken.user_id == user.id))

    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()

    reset_token = PasswordResetToken(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=now
        + timedelta(minutes=settings.password_reset_token_expire_minutes),
    )

    db.add(reset_token)
    db.commit()

    return raw_token


def reset_password(
    db: Session,
    raw_token: str,
    new_password: str,
) -> bool:
    """Validate a reset token and change the user's password."""

    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    now = datetime.now(UTC)

    reset_token = db.scalar(
        select(PasswordResetToken)
        .where(
            PasswordResetToken.token_hash == token_hash,
            PasswordResetToken.used_at.is_(None),
            PasswordResetToken.expires_at > now,
        )
        .with_for_update()
    )

    if reset_token is None:
        return False

    user = db.scalar(select(User).where(User.id == reset_token.user_id))

    if user is None or not user.is_active:
        return False

    user.hashed_password = hash_password(new_password)
    user.token_version += 1
    reset_token.used_at = now

    db.commit()

    return True
