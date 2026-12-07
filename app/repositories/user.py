from uuid import UUID

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.models import User


def get_by_id(db: Session, user_id: UUID) -> User | None:
    """Retrieve a user by their unique ID.

    Args:
        db: Database session.
        user_id: UUID of the user to retrieve.

    Returns:
        User object if found, None otherwise.
    """
    return db.get(User, user_id)


def get_by_username(db: Session, username: str) -> User | None:
    """Retrieve a user by their username.

    Args:
        db: Database session.
        username: Username to search for.

    Returns:
        User object if found, None otherwise.
    """
    statement = select(User).where(User.username == username)
    return db.scalar(statement)


def get_by_email(db: Session, email: str) -> User | None:
    """Retrieve a user by their email address.

    Args:
        db: Database session.
        email: Email address to search for.

    Returns:
        User object if found, None otherwise.
    """
    statement = select(User).where(User.email == email)
    return db.scalar(statement)


def get_all(
    db: Session,
    skip: int = 0,
    limit: int = 100,
) -> list[User]:
    """Retrieve a paginated list of all users, ordered by creation date (newest first).

    Args:
        db: Database session.
        skip: Number of records to skip (for pagination).
        limit: Maximum number of records to return.

    Returns:
        List of User objects.
    """
    statement = select(User).order_by(User.created_at.desc()).offset(skip).limit(limit)

    return list(db.scalars(statement).all())


def create(db: Session, user: User) -> User:
    """Persist a new user to the database.

    Args:
        db: Database session.
        user: User object to persist (should not have an ID set).

    Returns:
        The persisted User object with generated ID and timestamps.
    """
    db.add(user)
    db.flush()
    db.refresh(user)

    return user


def update(db: Session, user: User, update_data: dict) -> User:
    """Update a user's attributes with the provided data.

    Args:
        db: Database session.
        user: Existing User object to update.
        update_data: Dictionary of field names and new values.

    Returns:
        The updated User object.
    """
    for field, value in update_data.items():
        setattr(user, field, value)

    db.flush()
    db.refresh(user)

    return user


def count_active_admins(db: Session) -> int:
    """Count the number of active administrators in the system.

    Used to enforce the constraint that at least one active admin must exist.

    Args:
        db: Database session.

    Returns:
        Count of active ADMIN users.
    """
    statement = select(func.count(User.id)).where(
        User.role == "ADMIN",
        User.is_active.is_(True),
    )

    return db.scalar(statement) or 0


def lock_admin_changes(db: Session) -> None:
    """Acquire an advisory transaction lock for admin membership changes.

    Prevents race conditions when deactivating the last admin or changing
    admin roles. Uses PostgreSQL advisory locks; no-op on SQLite (tests).

    Args:
        db: Database session.
    """
    if db.get_bind().dialect.name == "postgresql":
        db.execute(text("SELECT pg_advisory_xact_lock(74201931)"))


def refresh_user(db: Session, user: User) -> User:
    """Refresh a user object with the latest database state.

    Useful after acquiring a lock to re-check current values.

    Args:
        db: Database session.
        user: User object to refresh.

    Returns:
        The refreshed User object.
    """
    db.refresh(user)
    return user
