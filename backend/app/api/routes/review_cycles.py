"""Review cycle HTTP routes.

This file is called by the top-level API router.
It calls review schemas, auth dependencies, and review services.
A junior engineer often hides workflow transitions inside ORM update code instead of making them explicit here and in services.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.auth import ActorContext, get_actor_context
from app.core.responses import success_response
from app.db.session import get_db_session
from app.repositories.audit_repository import AuditRepository
from app.repositories.review_repository import ReviewRepository
from app.schemas.review import ReviewCycleRead, ReviewSubmissionResult, SelfReviewSubmission
from app.services.audit_service import AuditService
from app.services.review_service import ReviewService

router = APIRouter(prefix="/review-cycles")


def build_review_service(session: Session) -> ReviewService:
    audit_service = AuditService(AuditRepository(session))
    return ReviewService(ReviewRepository(session), audit_service)


@router.get("")
def list_review_cycles(
    actor: ActorContext = Depends(get_actor_context),
    session: Session = Depends(get_db_session),
) -> dict:
    service = build_review_service(session)
    cycles = service.list_cycles(actor)
    return success_response([ReviewCycleRead.model_validate(cycle).model_dump() for cycle in cycles])


@router.post("/{cycle_id}/submit-self-review")
def submit_self_review(
    cycle_id: str,
    payload: SelfReviewSubmission,
    actor: ActorContext = Depends(get_actor_context),
    session: Session = Depends(get_db_session),
) -> dict:
    service = build_review_service(session)
    result = service.submit_self_review(actor, cycle_id, payload)
    return success_response(ReviewSubmissionResult.model_validate(result).model_dump())
