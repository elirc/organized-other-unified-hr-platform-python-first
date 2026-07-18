"""Shared SQLAlchemy declarative base and common ORM mixins.

This file is called by every model module and Alembic metadata setup.
It calls SQLAlchemy declarative helpers and timestamp defaults.
A junior engineer often forgets common timestamp fields and ends up with inconsistent auditability across tables.
"""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import DateTime, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utc_now() -> datetime:
    """Return a timezone-aware UTC timestamp."""

    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    """Base class for all ORM models."""


class IdMixin:
    """Mixin for UUID-style string primary keys."""

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))


class TimestampMixin:
    """Mixin for consistent created/updated timestamps."""

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
