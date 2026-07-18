"""Worker-style integration job processor isolated from HTTP route handlers.

This file is called by the integration service and could later be called by a real worker.
It calls integration repositories plus audit logging to execute job state transitions.
A junior engineer often performs route-coupled processing here and loses the ability to swap in a queue worker later.
"""

from datetime import datetime, timezone

from app.core.auth import ActorContext
from app.core.enums import AuditAction, IntegrationJobStatus, IntegrationLogLevel
from app.models.integration import IntegrationLog
from app.repositories.integration_repository import IntegrationRepository
from app.services.audit_service import AuditService


class IntegrationProcessor:
    def __init__(self, integration_repository: IntegrationRepository, audit_service: AuditService) -> None:
        self.integration_repository = integration_repository
        self.audit_service = audit_service

    def process_available_jobs(self, *, actor: ActorContext, tenant_id: str, limit: int) -> dict:
        processed = []
        jobs = self.integration_repository.list_processible_jobs(tenant_id, limit)

        for job in jobs:
            job.status = IntegrationJobStatus.PROCESSING
            job.attempts += 1
            job.last_run_at = datetime.now(timezone.utc)
            self._log(tenant_id, job.id, IntegrationLogLevel.INFO, "Job processing started", {"attempt": job.attempts})

            should_fail = bool(job.payload.get("force_fail"))
            if should_fail:
                job.status = IntegrationJobStatus.RETRY_REQUIRED
                job.error_message = "Simulated upstream integration failure"
                self._log(
                    tenant_id,
                    job.id,
                    IntegrationLogLevel.ERROR,
                    "Job failed and requires retry",
                    {"reason": "force_fail payload flag"},
                )
            else:
                job.status = IntegrationJobStatus.SUCCEEDED
                job.error_message = None
                self._log(tenant_id, job.id, IntegrationLogLevel.INFO, "Job completed successfully", None)

            self.audit_service.record(
                actor=actor,
                action=AuditAction.INTEGRATION_JOB_PROCESSED,
                entity_type="integration_job",
                entity_id=job.id,
                details={"status": job.status, "attempts": job.attempts},
            )
            processed.append({"job_id": job.id, "status": job.status})

        self.integration_repository.commit()
        return {"processed": processed, "count": len(processed)}

    def _log(self, tenant_id: str, job_id: str, level: IntegrationLogLevel, message: str, details: dict | None) -> None:
        log = IntegrationLog(
            tenant_id=tenant_id,
            integration_job_id=job_id,
            level=level,
            message=message,
            details=details,
        )
        self.integration_repository.create_log(log)

        # Senior note: if processing becomes parallelized later, row locking and idempotency
        # protections belong around job claiming, not just around status updates.
