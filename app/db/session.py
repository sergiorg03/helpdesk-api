from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,  # Validates connections before use to handle stale connections
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,  # Prevents automatic flushes; explicit flush/commit required
    autocommit=False,  # Requires explicit commit() for transactions
)
