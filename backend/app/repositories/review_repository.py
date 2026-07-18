"""Repository for review-cycle, assignment, and response persistence.

This file is called by review services.
It calls SQLAlchemy queries with tenant filters to keep workflow reads isolated.
A junior engineer often forgets that assignments and responses are tenant-owned too, not just cycles.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.review import ReviewAssignment, ReviewCycle, ReviewResponse


class ReviewRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list_cycles(self, tenant_id: str) -> list[ReviewCycle]:
        stmt = select(ReviewCycle).where(ReviewCycle.tenant_id == tenant_id).order_by(ReviewCycle.created_at.desc())
        return list(self.session.scalars(stmt))

    def get_cycle(self, tenant_id: str, cycle_id: str) -> ReviewCycle | None:
        stmt = select(ReviewCycle).where(ReviewCycle.tenant_id == tenant_id, ReviewCycle.id == cycle_id)
        return self.session.scalar(stmt)

    def get_assignment(self, tenant_id: str, cycle_id: str, assignment_id: str) -> ReviewAssignment | None:
        stmt = select(ReviewAssignment).where(
            ReviewAssignment.tenant_id == tenant_id,
            ReviewAssignment.review_cycle_id == cycle_id,
            ReviewAssignment.id == assignment_id,
        )
        return self.session.scalar(stmt)

    def get_response_for_assignment(self, tenant_id: str, assignment_id: str) -> ReviewResponse | None:
        stmt = select(ReviewResponse).where(
            ReviewResponse.tenant_id == tenant_id,
            ReviewResponse.review_assignment_id == assignment_id,
        )
        return self.session.scalar(stmt)

    def create_response(self, response: ReviewResponse) -> ReviewResponse:
        self.session.add(response)
        return response

    def flush(self) -> None:
        self.session.flush()

    def commit(self) -> None:
        self.session.commit()
