import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from pwdlib import PasswordHash

from app.core.config import settings

password_hash = PasswordHash.recommended()  # Argon2id via pwdlib


def hash_password(password: str) -> str:
    """Generate a secure Argon2id password hash.

    Args:
        password: Plaintext password to hash.

    Returns:
        Argon2id hash string (includes salt, parameters, and hash).
    """
    return password_hash.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str,
) -> bool:
    """Verify a plaintext password against its Argon2id hash.

    Args:
        plain_password: Plaintext password to verify.
        hashed_password: Stored Argon2id hash from database.

    Returns:
        True if password matches, False otherwise.
    """
    return password_hash.verify(plain_password, hashed_password)


DUMMY_PASSWORD_HASH = password_hash.hash(secrets.token_urlsafe(32))


def create_access_token(
    subject: str, expires_delta: timedelta | None = None, token_version: int = 0,
) -> str:
    """Create a signed JWT access token.

    Args:
        subject: Token subject (typically user ID as string).
        expires_delta: Custom expiration (defaults to settings.access_token_expire_minutes).

    Returns:
        Encoded JWT string.
    """
    if expires_delta is None:
        expires_delta = timedelta(minutes=settings.access_token_expire_minutes)

    expire = datetime.now(UTC) + expires_delta

    payload: dict[str, Any] = {
        "sub": subject,
        "exp": expire,
        "ver": token_version,
    }

    return jwt.encode(
        payload,
        settings.secret_key,
        algorithm=settings.algorithm,
    )


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT access token.

    Args:
        token: Encoded JWT string.

    Returns:
        Decoded payload containing the required 'sub' and 'exp' claims.

    Raises:
        jwt.InvalidTokenError: If the token is invalid, expired,
            malformed, or missing required claims.
    """
    return jwt.decode(
        token,
        settings.secret_key,
        algorithms=[settings.algorithm],
        options={"require": ["sub", "exp"]},
    )
