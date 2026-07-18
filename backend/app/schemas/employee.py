"""Employee API schemas for request validation and response shaping.

This file is called by employee routes at the HTTP boundary.
It calls shared enums and Pydantic validation so invalid payloads fail before service logic runs.
A junior engineer often relies on ORM defaults instead of defining an explicit API contract here.
"""

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.core.enums import EmploymentStatus


class EmployeeCreate(BaseModel):
    external_id: str = Field(min_length=1, max_length=100)
    first_name: str = Field(min_length=1, max_length=120)
    last_name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    title: str = Field(min_length=1, max_length=255)
    manager_id: str | None = None
    org_unit_id: str | None = None
    employment_status: EmploymentStatus = EmploymentStatus.ACTIVE
    compensation_amount: Decimal | None = Field(default=None, ge=0)
    compensation_currency: str | None = Field(default=None, min_length=3, max_length=3)
    start_date: date | None = None
    end_date: date | None = None


class EmployeeUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=120)
    last_name: str | None = Field(default=None, min_length=1, max_length=120)
    email: EmailStr | None = None
    title: str | None = Field(default=None, min_length=1, max_length=255)
    manager_id: str | None = None
    org_unit_id: str | None = None
    employment_status: EmploymentStatus | None = None
    compensation_amount: Decimal | None = Field(default=None, ge=0)
    compensation_currency: str | None = Field(default=None, min_length=3, max_length=3)
    start_date: date | None = None
    end_date: date | None = None


class EmployeeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    tenant_id: str
    external_id: str
    first_name: str
    last_name: str
    email: str
    title: str
    manager_id: str | None
    org_unit_id: str | None
    employment_status: EmploymentStatus
    compensation_amount: Decimal | None
    compensation_currency: str | None
    start_date: date | None
    end_date: date | None
