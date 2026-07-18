"""Tenant, user, and membership models for identity and multi-tenancy.

This file is called by auth/session resolution, repositories, services, and seeds.
It calls only shared enums and the SQLAlchemy base layer.
A junior engineer often treats tenant membership as optional glue instead of the main authorization anchor for tenant-scoped actions.
"""

from sqlalchemy import Enum, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import PlatformRole, TenantRole
from app.db.base import Base, IdMixin, TimestampMixin


class Tenant(IdMixin, TimestampMixin, Base):
    __tablename__ = "tenants"

    name: Mapped[str] = mapped_column(String(120), unique=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True)

    memberships: Mapped[list["TenantMembership"]] = relationship(back_populates="tenant")


class User(IdMixin, TimestampMixin, Base):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(255))
    platform_role: Mapped[PlatformRole] = mapped_column(Enum(PlatformRole), default=PlatformRole.NONE)

    memberships: Mapped[list["TenantMembership"]] = relationship(back_populates="user")


class TenantMembership(IdMixin, TimestampMixin, Base):
    __tablename__ = "tenant_memberships"
    __table_args__ = (
        Index("ix_memberships_user_tenant", "user_id", "tenant_id", unique=True),
    )

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"), index=True)
    employee_id: Mapped[str | None] = mapped_column(ForeignKey("employees.id"), nullable=True)
    tenant_role: Mapped[TenantRole] = mapped_column(Enum(TenantRole))
    is_active: Mapped[bool] = mapped_column(default=True)

    user: Mapped["User"] = relationship(back_populates="memberships")
    tenant: Mapped["Tenant"] = relationship(back_populates="memberships")
    employee: Mapped["Employee | None"] = relationship(foreign_keys=[employee_id])

    # Senior note: membership drift is a long-term risk. If employee ownership changes,
    # stale membership.employee_id links can quietly create authorization bugs.
