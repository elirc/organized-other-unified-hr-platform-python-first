"""Audit log model for explicit write-side observability.

This file is called by services that perform sensitive writes.
It calls the shared audit action enum and the SQLAlchemy base layer.
A junior engineer often remembers entity updates but forgets to record who triggered them and in what tenant context.
"""

from sqlalchemy import JSON, Enum, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import AuditAction
from app.db.base import Base, IdMixin, TimestampMixin


class AuditLog(IdMixin, TimestampMixin, Base):
    __tablename__ = "audit_logs"
    __table_args__ = (Index("ix_audit_logs_tenant_entity", "tenant_id", "entity_type", "entity_id"),)

    tenant_id: Mapped[str | None] = mapped_column(ForeignKey("tenants.id"), nullable=True, index=True)
    actor_user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    actor_membership_id: Mapped[str | None] = mapped_column(ForeignKey("tenant_memberships.id"), nullable=True)
    action: Mapped[AuditAction] = mapped_column(Enum(AuditAction))
    entity_type: Mapped[str] = mapped_column(String(120))
    entity_id: Mapped[str] = mapped_column(String(36))
    details: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Senior note: audit coverage gaps become compliance incidents later. Keeping audit
    # writes explicit in services is less magical, but far easier to review for omissions.
