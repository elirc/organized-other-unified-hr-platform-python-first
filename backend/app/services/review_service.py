"""Business logic for review-cycle reads and self-review submission.

This file is called by review routes.
It calls permission guards, review repositories, and audit logging.
A junior engineer often updates assignment status before validating cycle state and actor ownership, which creates invalid workflow history.
"""

from datetime import datetime, timezone

from app.core.auth import ActorContext
from app.core.enums import (
    AuditAction,
    PlatformRole,
    ReviewAssignmentStatus,
    ReviewAssignmentType,
    ReviewCycleStatus,
    TenantRole,
)
from app.core.exceptions import AppError
from app.core.permissions import require_employee_link, require_tenant_role
from app.models.review import ReviewResponse
from app.repositories.review_repository import ReviewRepository
from app.schemas.review import SelfReviewSubmission
from app.services.audit_service import AuditService


class ReviewService:
    def __init__(self, review_repository: ReviewRepository, audit_service: AuditService) -> None:
        self.review_repository = review_repository
        self.audit_service = audit_service

    def list_cycles(self, actor: ActorContext):
        if actor.platform_role != PlatformRole.NONE:
            return self.review_repository.list_cycles(actor.tenant.id)
        require_tenant_role(
            actor,
            {TenantRole.TENANT_ADMIN, TenantRole.HR_ADMIN, TenantRole.MANAGER, TenantRole.EMPLOYEE},
        )
        return self.review_repository.list_cycles(actor.tenant.id)

    def submit_self_review(self, actor: ActorContext, cycle_id: str, payload: SelfReviewSubmission) -> dict:
        employee_id = require_employee_link(actor)
        cycle = self.review_repository.get_cycle(actor.tenant.id, cycle_id)
        if not cycle:
            raise AppError("Review cycle not found", status_code=404)
        if cycle.status != ReviewCycleStatus.SELF_REVIEW:
            raise AppError("Self review submission is not allowed in the current cycle state", status_code=409)

        assignment = self.review_repository.get_assignment(actor.tenant.id, cycle_id, payload.assignment_id)
        if not assignment:
            raise AppError("Review assignment not found", status_code=404)
        if assignment.assignment_type != ReviewAssignmentType.SELF:
            raise AppError("Only self-review assignments can be submitted here", status_code=400)
        if assignment.subject_employee_id != employee_id:
            raise AppError("You can only submit your own self review", status_code=403)
        if assignment.status not in {ReviewAssignmentStatus.PENDING, ReviewAssignmentStatus.IN_PROGRESS}:
            raise AppError("Invalid review assignment status transition", status_code=409)
        if self.review_repository.get_response_for_assignment(actor.tenant.id, assignment.id):
            raise AppError("A response already exists for this assignment", status_code=409)

        submitted_at = datetime.now(timezone.utc)
        response = ReviewResponse(
            tenant_id=actor.tenant.id,
            review_assignment_id=assignment.id,
            submitted_by_membership_id=actor.membership.id if actor.membership else "",
            responses=payload.responses,
            submitted_at=submitted_at,
        )
        assignment.status = ReviewAssignmentStatus.SUBMITTED
        self.review_repository.create_response(response)
        self.review_repository.flush()
        self.audit_service.record(
            actor=actor,
            action=AuditAction.SELF_REVIEW_SUBMITTED,
            entity_type="review_assignment",
            entity_id=assignment.id,
            details={"review_cycle_id": cycle.id},
        )
        self.review_repository.commit()
        return {
            "assignment_id": assignment.id,
            "review_response_id": response.id,
            "assignment_status": assignment.status,
            "submitted_at": submitted_at,
        }

        # Senior note: concurrent double-submit attempts can still race here if two requests
        # arrive together; a real system should add transactional uniqueness protection.
