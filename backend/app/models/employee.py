"""HRIS models for org structure and employee records.

This file is called by employee services, auth context resolution, and review workflows.
It calls shared enums plus SQLAlchemy mapping primitives.
A junior engineer often forgets that manager and org-unit references must be tenant-consistent, not just foreign-key valid.
"""

from datetime import date

from sqlalchemy import Date, Enum, ForeignKey, Index, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import EmploymentStatus
from app.db.base import Base, IdMixin, TimestampMixin


class OrgUnit(IdMixin, TimestampMixin, Base):
    __tablename__ = "org_units"
    __table_args__ = (Index("ix_org_units_tenant_name", "tenant_id", "name"),)

    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"), index=True)
    name: Mapped[str] = mapped_column(String(255))
    parent_id: Mapped[str | None] = mapped_column(ForeignKey("org_units.id"), nullable=True)

    parent: Mapped["OrgUnit | None"] = relationship(remote_side="OrgUnit.id")


class Employee(IdMixin, TimestampMixin, Base):
    __tablename__ = "employees"
    __table_args__ = (
        Index("ix_employees_tenant_email", "tenant_id", "email", unique=True),
        Index("ix_employees_tenant_external_id", "tenant_id", "external_id", unique=True),
    )

    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"), index=True)
    external_id: Mapped[str] = mapped_column(String(100))
    first_name: Mapped[str] = mapped_column(String(120))
    last_name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255))
    title: Mapped[str] = mapped_column(String(255))
    manager_id: Mapped[str | None] = mapped_column(ForeignKey("employees.id"), nullable=True)
    org_unit_id: Mapped[str | None] = mapped_column(ForeignKey("org_units.id"), nullable=True)
    employment_status: Mapped[EmploymentStatus] = mapped_column(Enum(EmploymentStatus), default=EmploymentStatus.ACTIVE)
    compensation_amount: Mapped[float | None] = mapped_column(Numeric(12, 2), nullable=True)
    compensation_currency: Mapped[str | None] = mapped_column(String(3), nullable=True)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    manager: Mapped["Employee | None"] = relationship(remote_side="Employee.id")
    org_unit: Mapped["OrgUnit | None"] = relationship()

    # Senior note: child entity authorization gaps often start here when teams later
    # add addresses, salary history, or documents without preserving tenant constraints.
