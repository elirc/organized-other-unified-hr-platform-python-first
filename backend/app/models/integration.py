"""Integration and job-processing models for tenant-scoped sync operations.

This file is called by integration services, repositories, jobs, and tests.
It calls shared enums plus SQLAlchemy JSON fields for config and payload storage.
A junior engineer often lets job execution concerns bleed into route handlers instead of preserving a worker seam.
"""

from datetime import datetime

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import IntegrationDirection, IntegrationJobStatus, IntegrationLogLevel, IntegrationType
from app.db.base import Base, IdMixin, TimestampMixin


class IntegrationConfig(IdMixin, TimestampMixin, Base):
    __tablename__ = "integration_configs"
    __table_args__ = (Index("ix_integration_configs_tenant_name", "tenant_id", "name", unique=True),)

    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"), index=True)
    name: Mapped[str] = mapped_column(String(255))
    integration_type: Mapped[IntegrationType] = mapped_column(Enum(IntegrationType))
    direction: Mapped[IntegrationDirection] = mapped_column(Enum(IntegrationDirection))
    is_enabled: Mapped[bool] = mapped_column(default=True)
    base_settings: Mapped[dict] = mapped_column(JSON, default=dict)


class MappingRule(IdMixin, TimestampMixin, Base):
    __tablename__ = "mapping_rules"
    __table_args__ = (Index("ix_mapping_rules_config_source", "integration_config_id", "source_field"),)

    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"), index=True)
    integration_config_id: Mapped[str] = mapped_column(ForeignKey("integration_configs.id"), index=True)
    source_field: Mapped[str] = mapped_column(String(255))
    target_field: Mapped[str] = mapped_column(String(255))
    transform_type: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_required: Mapped[bool] = mapped_column(default=False)


class IntegrationJob(IdMixin, TimestampMixin, Base):
    __tablename__ = "integration_jobs"
    __table_args__ = (Index("ix_integration_jobs_tenant_status", "tenant_id", "status"),)

    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"), index=True)
    integration_config_id: Mapped[str] = mapped_column(ForeignKey("integration_configs.id"), index=True)
    requested_by_membership_id: Mapped[str | None] = mapped_column(ForeignKey("tenant_memberships.id"), nullable=True)
    status: Mapped[IntegrationJobStatus] = mapped_column(Enum(IntegrationJobStatus), default=IntegrationJobStatus.QUEUED)
    job_type: Mapped[str] = mapped_column(String(120))
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class IntegrationLog(IdMixin, TimestampMixin, Base):
    __tablename__ = "integration_logs"
    __table_args__ = (Index("ix_integration_logs_job", "integration_job_id", "created_at"),)

    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"), index=True)
    integration_job_id: Mapped[str] = mapped_column(ForeignKey("integration_jobs.id"), index=True)
    level: Mapped[IntegrationLogLevel] = mapped_column(Enum(IntegrationLogLevel))
    message: Mapped[str] = mapped_column(Text)
    details: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Senior note: logs can grow very quickly. In a real system this table needs retention,
    # indexing review, and probably an export path before support workflows depend on it.
