"""Integration API schemas for configs, jobs, and processing requests.

This file is called by integration routes.
It calls shared enums and Pydantic validation to keep support and operator actions reviewable.
A junior engineer often lets “debug” payloads become untyped backdoors into job behavior.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.core.enums import (
    IntegrationDirection,
    IntegrationJobStatus,
    IntegrationLogLevel,
    IntegrationType,
)


class IntegrationConfigRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    tenant_id: str
    name: str
    integration_type: IntegrationType
    direction: IntegrationDirection
    is_enabled: bool
    base_settings: dict


class IntegrationLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    level: IntegrationLogLevel
    message: str
    details: dict | None
    created_at: datetime


class IntegrationJobCreate(BaseModel):
    integration_config_id: str
    job_type: str = Field(min_length=1, max_length=120)
    payload: dict = Field(default_factory=dict)


class IntegrationJobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    tenant_id: str
    integration_config_id: str
    status: IntegrationJobStatus
    job_type: str
    payload: dict
    attempts: int
    error_message: str | None
    last_run_at: datetime | None
    created_at: datetime
    logs: list[IntegrationLogRead] = Field(default_factory=list)


class IntegrationJobsProcessRequest(BaseModel):
    limit: int = Field(default=10, ge=1, le=50)
