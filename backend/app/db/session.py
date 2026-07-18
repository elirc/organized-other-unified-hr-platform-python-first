"""Database engine and session factory setup.

This file is called by FastAPI dependencies, scripts, and tests.
It calls SQLAlchemy engine/session primitives and reads the configured database URL.
A junior engineer often shares one global Session instance across requests, which causes transaction leakage.
"""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()
engine = create_engine(settings.database_url, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db_session() -> Generator[Session, None, None]:
    """Provide a request-scoped SQLAlchemy session."""

    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
