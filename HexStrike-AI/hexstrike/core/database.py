"""Database management for HexStrike AI supporting PostgreSQL and SQLite."""

from __future__ import annotations

import logging
from collections.abc import Generator
from contextlib import contextmanager
from typing import Any

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import scoped_session, sessionmaker

from hexstrike.core.config import get_settings

logger = logging.getLogger(__name__)

# Base class for SQLAlchemy models
Base = declarative_base()


def _get_engine() -> Engine:
    """Create and return the SQLAlchemy engine with fallback mechanisms."""
    settings = get_settings()
    db_url = settings.database_url

    # Check if url starts with postgresql and try connecting
    if db_url.startswith("postgresql://") or db_url.startswith("postgresql+psycopg2://"):
        try:
            logger.info("Attempting to connect to PostgreSQL database...")
            engine = create_engine(
                db_url,
                pool_size=10,
                max_overflow=20,
                pool_pre_ping=True,
            )
            # Test connection
            with engine.connect() as conn:
                conn.execute(Base.metadata.schema.select_from())
            logger.info("PostgreSQL database connection successful.")
            return engine
        except Exception as e:
            logger.warning(
                "PostgreSQL connection failed. Falling back to SQLite. Error: %s",
                e,
            )
            # Override database_url dynamically to use SQLite
            db_url = "sqlite:///hexstrike.db"

    # SQLite Configuration
    logger.info("Using SQLite database at: %s", db_url)
    connect_args = {}
    if db_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False

    engine = create_engine(db_url, connect_args=connect_args)

    # Enable foreign keys for SQLite
    if db_url.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def set_sqlite_pragma(dbapi_connection: Any, connection_record: Any) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


# Create engine and session factories
engine = _get_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
db_session = scoped_session(SessionLocal)


@contextmanager
def get_db() -> Generator[scoped_session, None, None]:
    """Provide a transactional database context for operations."""
    session = db_session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def init_db() -> None:
    """Initialize the database by creating all defined tables."""
    logger.info("Initializing database tables...")
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables initialized successfully.")
