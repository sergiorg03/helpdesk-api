from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models.

    Provides the declarative base for model definitions. All models in the application
    should inherit from this class to ensure consistent configuration and metadata.
    """
    pass
