from collections.abc import Generator

from sqlalchemy.orm import Session

from app.db.session import SessionLocal


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that provides a database session.

    Creates a new SQLAlchemy session for each request and ensures it is properly
    closed after the request completes, even if an exception occurs.

    Yields:
        Session: A SQLAlchemy database session bound to the application's engine.

    Usage:
        @app.get("/items")
        def read_items(db: Session = Depends(get_db)):
            return db.query(Item).all()
    """
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
