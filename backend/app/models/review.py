"""Performance-review workflow models for cycles, goals, assignments, and responses.

This file is called by review services, repositories, and tests.
It calls shared status enums so workflow rules stay explicit and auditable.
A junior engineer often assumes foreign keys are enough to protect workflow correctness, but state transitions must still be validated in services.
"""

from datetime import date, datetime

from sqlalchemy import JSON, Date, DateTime, Enum, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import (
    CalibrationSessionStatus,
    FeedbackRequestStatus,
    GoalStatus,
    ReviewAssignmentStatus,
    ReviewAssignmentType,
    ReviewCycleStatus,
)
from app.db.base import Base, IdMixin, TimestampMixin


class ReviewCycle(IdMixin, TimestampMixin, Base):
    __tablename__ = "review_cycles"
    __table_args__ = (Index("ix_review_cycles_tenant_status", "tenant_id", "status"),)

    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"), index=True)
    name: Mapped[str] = mapped_column(String(255))
    status: Mapped[ReviewCycleStatus] = mapped_column(Enum(ReviewCycleStatus), default=ReviewCycleStatus.DRAFT)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)


class Goal(IdMixin, TimestampMixin, Base):
    __tablename__ = "goals"
    __table_args__ = (Index("ix_goals_tenant_employee", "tenant_id", "employee_id"),)

    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"), index=True)
    employee_id: Mapped[str] = mapped_column(ForeignKey("employees.id"), index=True)
    review_cycle_id: Mapped[str | None] = mapped_column(ForeignKey("review_cycles.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    status: Mapped[GoalStatus] = mapped_column(Enum(GoalStatus), default=GoalStatus.NOT_STARTED)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)


class ReviewAssignment(IdMixin, TimestampMixin, Base):
    __tablename__ = "review_assignments"
    __table_args__ = (Index("ix_assignments_tenant_cycle_status", "tenant_id", "review_cycle_id", "status"),)

    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"), index=True)
    review_cycle_id: Mapped[str] = mapped_column(ForeignKey("review_cycles.id"), index=True)
    subject_employee_id: Mapped[str] = mapped_column(ForeignKey("employees.id"), index=True)
    reviewer_employee_id: Mapped[str | None] = mapped_column(ForeignKey("employees.id"), nullable=True)
    assignment_type: Mapped[ReviewAssignmentType] = mapped_column(Enum(ReviewAssignmentType))
    status: Mapped[ReviewAssignmentStatus] = mapped_column(Enum(ReviewAssignmentStatus), default=ReviewAssignmentStatus.PENDING)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)


class ReviewResponse(IdMixin, TimestampMixin, Base):
    __tablename__ = "review_responses"
    __table_args__ = (Index("ix_responses_tenant_assignment", "tenant_id", "review_assignment_id", unique=True),)

    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"), index=True)
    review_assignment_id: Mapped[str] = mapped_column(ForeignKey("review_assignments.id"), index=True)
    submitted_by_membership_id: Mapped[str] = mapped_column(ForeignKey("tenant_memberships.id"))
    responses: Mapped[dict] = mapped_column(JSON)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class FeedbackRequest(IdMixin, TimestampMixin, Base):
    __tablename__ = "feedback_requests"
    __table_args__ = (Index("ix_feedback_requests_tenant_status", "tenant_id", "status"),)

    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"), index=True)
    review_cycle_id: Mapped[str] = mapped_column(ForeignKey("review_cycles.id"), index=True)
    requester_employee_id: Mapped[str] = mapped_column(ForeignKey("employees.id"))
    recipient_employee_id: Mapped[str] = mapped_column(ForeignKey("employees.id"))
    prompt: Mapped[str] = mapped_column(String(1000))
    status: Mapped[FeedbackRequestStatus] = mapped_column(Enum(FeedbackRequestStatus), default=FeedbackRequestStatus.REQUESTED)


class CalibrationSession(IdMixin, TimestampMixin, Base):
    __tablename__ = "calibration_sessions"
    __table_args__ = (Index("ix_calibration_sessions_tenant_cycle", "tenant_id", "review_cycle_id"),)

    tenant_id: Mapped[str] = mapped_column(ForeignKey("tenants.id"), index=True)
    review_cycle_id: Mapped[str] = mapped_column(ForeignKey("review_cycles.id"), index=True)
    name: Mapped[str] = mapped_column(String(255))
    status: Mapped[CalibrationSessionStatus] = mapped_column(
        Enum(CalibrationSessionStatus),
        default=CalibrationSessionStatus.DRAFT,
    )

    # Senior note: review systems often pick up cross-cycle reporting later, and that is
    # where query-shape and N+1 problems start unless repository read models stay deliberate.
