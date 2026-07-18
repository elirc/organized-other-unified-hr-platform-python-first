"""Repository for integration config, job, and log persistence.

This file is called by integration services and the integration processor.
It calls SQLAlchemy queries and keeps tenant filters explicit on every tenant-owned read.
A junior engineer often filters jobs by config only and forgets that config ownership must still align with the active tenant.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.enums import IntegrationJobStatus
from app.models.integration import IntegrationConfig, IntegrationJob, IntegrationLog


class IntegrationRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list_configs(self, tenant_id: str) -> list[IntegrationConfig]:
        stmt = select(IntegrationConfig).where(IntegrationConfig.tenant_id == tenant_id).order_by(IntegrationConfig.name)
        return list(self.session.scalars(stmt))

    def get_config(self, tenant_id: str, config_id: str) -> IntegrationConfig | None:
        stmt = select(IntegrationConfig).where(
            IntegrationConfig.tenant_id == tenant_id,
            IntegrationConfig.id == config_id,
        )
        return self.session.scalar(stmt)

    def list_jobs(self, tenant_id: str) -> list[IntegrationJob]:
        stmt = select(IntegrationJob).where(IntegrationJob.tenant_id == tenant_id).order_by(IntegrationJob.created_at.desc())
        return list(self.session.scalars(stmt))

    def get_job(self, tenant_id: str, job_id: str) -> IntegrationJob | None:
        stmt = select(IntegrationJob).where(IntegrationJob.tenant_id == tenant_id, IntegrationJob.id == job_id)
        return self.session.scalar(stmt)

    def list_logs_for_job(self, tenant_id: str, job_id: str) -> list[IntegrationLog]:
        stmt = (
            select(IntegrationLog)
            .where(IntegrationLog.tenant_id == tenant_id, IntegrationLog.integration_job_id == job_id)
            .order_by(IntegrationLog.created_at)
        )
        return list(self.session.scalars(stmt))

    def list_processible_jobs(self, tenant_id: str, limit: int) -> list[IntegrationJob]:
        stmt = (
            select(IntegrationJob)
            .where(
                IntegrationJob.tenant_id == tenant_id,
                IntegrationJob.status.in_([IntegrationJobStatus.QUEUED, IntegrationJobStatus.RETRY_REQUIRED]),
            )
            .order_by(IntegrationJob.created_at)
            .limit(limit)
        )
        return list(self.session.scalars(stmt))

    def create_job(self, job: IntegrationJob) -> IntegrationJob:
        self.session.add(job)
        return job

    def create_log(self, log: IntegrationLog) -> IntegrationLog:
        self.session.add(log)
        return log

    def flush(self) -> None:
        self.session.flush()

    def commit(self) -> None:
        self.session.commit()
