"""Review API schemas for cycle reads and self-review submission.

This file is called by review routes.
It calls Pydantic to keep workflow payloads explicit and narrow.
A junior engineer often passes arbitrary nested JSON from the UI straight into persistence without a schema here.
"""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.core.enums import ReviewAssignmentStatus, ReviewCycleStatus


class ReviewCycleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    tenant_id: str
    name: str
    status: ReviewCycleStatus
    start_date: date | None
    end_date: date | None


class SelfReviewSubmission(BaseModel):
    assignment_id: str
    responses: dict[str, str | int | float | bool | list[str]] = Field(min_length=1)


class ReviewSubmissionResult(BaseModel):
    assignment_id: str
    review_response_id: str
    assignment_status: ReviewAssignmentStatus
    submitted_at: datetime
