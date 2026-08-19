"""
Database engine and session configuration for Inline Manager.

All ORM models (see models.py) inherit from `Base` defined here, so a
single `from app.database import Base` + `from app import models` import
is enough for Base.metadata to know about every table -- used by Alembic
and by Base.metadata.create_all() in local/dev setups.
"""

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://inline_user:inline_pass@localhost:5432/inline_manager",
)

# pool_pre_ping checks a pooled connection is alive before handing it out,
# so a connection that went stale (DB restart, managed-PG idle timeout)
# is transparently replaced instead of surfacing as a request-time error.
engine = create_engine(DATABASE_URL, pool_pre_ping=True)

SessionLocal = sessionmaker(autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Shared declarative base class for every ORM model in the app."""


def get_db() -> Session:
    """
    FastAPI dependency that yields a request-scoped SQLAlchemy session
    and always closes it afterwards, even if the request handler raises.

        @router.get("/skaters")
        def list_skaters(db: Session = Depends(get_db)):
            return db.query(Skater).all()
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
