"""Integration administration HTTP routes.

This file is called by the top-level API router.
It calls integration schemas, auth dependencies, and job processing services.
A junior engineer often invokes long-running processing directly in a route without isolating a worker-friendly seam.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.auth import ActorContext, get_actor_context
from app.core.responses import success_response
from app.db.session import get_db_session
from app.jobs.integration_processor import IntegrationProcessor
from app.repositories.audit_repository import AuditRepository
from app.repositories.integration_repository import IntegrationRepository
from app.schemas.integration import (
    IntegrationConfigRead,
    IntegrationJobCreate,
    IntegrationJobRead,
    IntegrationJobsProcessRequest,
)
from app.services.audit_service import AuditService
from app.services.integration_service import IntegrationService

router = APIRouter()


def build_integration_service(session: Session) -> IntegrationService:
    audit_service = AuditService(AuditRepository(session))
    integration_repository = IntegrationRepository(session)
    integration_processor = IntegrationProcessor(integration_repository, audit_service)
    return IntegrationService(integration_repository, audit_service, integration_processor)


@router.get("/integration-configs")
def list_integration_configs(
    actor: ActorContext = Depends(get_actor_context),
    session: Session = Depends(get_db_session),
) -> dict:
    service = build_integration_service(session)
    configs = service.list_configs(actor)
    return success_response([IntegrationConfigRead.model_validate(config).model_dump() for config in configs])


@router.get("/integration-jobs")
def list_integration_jobs(
    actor: ActorContext = Depends(get_actor_context),
    session: Session = Depends(get_db_session),
) -> dict:
    service = build_integration_service(session)
    jobs = service.list_jobs(actor)
    return success_response([IntegrationJobRead.model_validate(job).model_dump() for job in jobs])


@router.post("/integration-jobs")
def create_integration_job(
    payload: IntegrationJobCreate,
    actor: ActorContext = Depends(get_actor_context),
    session: Session = Depends(get_db_session),
) -> dict:
    service = build_integration_service(session)
    job = service.queue_job(actor, payload)
    return success_response(IntegrationJobRead.model_validate(job).model_dump())


@router.post("/integration-jobs/{job_id}/retry")
def retry_integration_job(
    job_id: str,
    actor: ActorContext = Depends(get_actor_context),
    session: Session = Depends(get_db_session),
) -> dict:
    service = build_integration_service(session)
    job = service.retry_job(actor, job_id)
    return success_response(IntegrationJobRead.model_validate(job).model_dump())


@router.post("/integration-jobs/process")
def process_integration_jobs(
    payload: IntegrationJobsProcessRequest,
    actor: ActorContext = Depends(get_actor_context),
    session: Session = Depends(get_db_session),
) -> dict:
    service = build_integration_service(session)
    result = service.process_jobs(actor, payload.limit)
    return success_response(result)
