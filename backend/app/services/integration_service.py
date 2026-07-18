"""Business logic for integration config reads and job lifecycle actions.

This file is called by integration routes.
It calls permission guards, integration repositories, audit logging, and the worker-style processor.
A junior engineer often treats retries as a generic update instead of enforcing explicit transition rules.
"""

from app.core.auth import ActorContext
from app.core.enums import AuditAction, IntegrationJobStatus, PlatformRole, TenantRole
from app.core.exceptions import AppError
from app.core.permissions import require_tenant_role
from app.jobs.integration_processor import IntegrationProcessor
from app.models.integration import IntegrationJob
from app.repositories.integration_repository import IntegrationRepository
from app.schemas.integration import IntegrationJobCreate
from app.services.audit_service import AuditService


class IntegrationService:
    def __init__(
        self,
        integration_repository: IntegrationRepository,
        audit_service: AuditService,
        integration_processor: IntegrationProcessor,
    ) -> None:
        self.integration_repository = integration_repository
        self.audit_service = audit_service
        self.integration_processor = integration_processor

    def list_configs(self, actor: ActorContext):
        self._require_integration_read(actor)
        return self.integration_repository.list_configs(actor.tenant.id)

    def list_jobs(self, actor: ActorContext):
        self._require_integration_read(actor)
        jobs = self.integration_repository.list_jobs(actor.tenant.id)
        for job in jobs:
            job.logs = self.integration_repository.list_logs_for_job(actor.tenant.id, job.id)  # type: ignore[attr-defined]
        return jobs

    def queue_job(self, actor: ActorContext, payload: IntegrationJobCreate) -> IntegrationJob:
        self._require_integration_write(actor)
        config = self.integration_repository.get_config(actor.tenant.id, payload.integration_config_id)
        if not config:
            raise AppError("Integration config not found", status_code=404)

        job = IntegrationJob(
            tenant_id=actor.tenant.id,
            integration_config_id=config.id,
            requested_by_membership_id=actor.membership.id if actor.membership else None,
            job_type=payload.job_type,
            payload=payload.payload,
            status=IntegrationJobStatus.QUEUED,
        )
        self.integration_repository.create_job(job)
        self.integration_repository.flush()
        self.audit_service.record(
            actor=actor,
            action=AuditAction.INTEGRATION_JOB_QUEUED,
            entity_type="integration_job",
            entity_id=job.id,
            details={"integration_config_id": config.id, "job_type": job.job_type},
        )
        self.integration_repository.commit()
        return job

    def retry_job(self, actor: ActorContext, job_id: str) -> IntegrationJob:
        self._require_integration_write(actor)
        job = self.integration_repository.get_job(actor.tenant.id, job_id)
        if not job:
            raise AppError("Integration job not found", status_code=404)
        if job.status not in {IntegrationJobStatus.FAILED, IntegrationJobStatus.RETRY_REQUIRED}:
            raise AppError("Only failed or retry-required jobs can be retried", status_code=409)

        job.status = IntegrationJobStatus.QUEUED
        job.error_message = None
        self.audit_service.record(
            actor=actor,
            action=AuditAction.INTEGRATION_JOB_RETRIED,
            entity_type="integration_job",
            entity_id=job.id,
            details={"previous_attempts": job.attempts},
        )
        self.integration_repository.commit()
        return job

    def process_jobs(self, actor: ActorContext, limit: int) -> dict:
        self._require_integration_write(actor)
        return self.integration_processor.process_available_jobs(actor=actor, tenant_id=actor.tenant.id, limit=limit)

    def _require_integration_read(self, actor: ActorContext) -> None:
        if actor.platform_role in {PlatformRole.PLATFORM_ADMIN, PlatformRole.PLATFORM_SUPPORT}:
            return
        require_tenant_role(actor, {TenantRole.TENANT_ADMIN, TenantRole.HR_ADMIN, TenantRole.INTEGRATION_ADMIN})

    def _require_integration_write(self, actor: ActorContext) -> None:
        if actor.platform_role == PlatformRole.PLATFORM_ADMIN:
            return
        require_tenant_role(actor, {TenantRole.TENANT_ADMIN, TenantRole.HR_ADMIN, TenantRole.INTEGRATION_ADMIN})
