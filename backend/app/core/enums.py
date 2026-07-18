"""Shared enums for roles, statuses, and other cross-module constants.

This file is called by SQLAlchemy models, Pydantic schemas, services, and tests.
It calls only Python enum primitives so status logic stays consistent across layers.
A junior engineer often duplicates string literals in services and silently breaks state transitions.
"""

from enum import StrEnum


class PlatformRole(StrEnum):
    NONE = "NONE"
    PLATFORM_ADMIN = "PLATFORM_ADMIN"
    PLATFORM_SUPPORT = "PLATFORM_SUPPORT"


class TenantRole(StrEnum):
    TENANT_ADMIN = "TENANT_ADMIN"
    HR_ADMIN = "HR_ADMIN"
    MANAGER = "MANAGER"
    EMPLOYEE = "EMPLOYEE"
    INTEGRATION_ADMIN = "INTEGRATION_ADMIN"


class EmploymentStatus(StrEnum):
    ACTIVE = "ACTIVE"
    LEAVE = "LEAVE"
    TERMINATED = "TERMINATED"
    PENDING = "PENDING"


class ReviewCycleStatus(StrEnum):
    DRAFT = "DRAFT"
    SELF_REVIEW = "SELF_REVIEW"
    MANAGER_REVIEW = "MANAGER_REVIEW"
    CALIBRATION = "CALIBRATION"
    CLOSED = "CLOSED"


class GoalStatus(StrEnum):
    NOT_STARTED = "NOT_STARTED"
    IN_PROGRESS = "IN_PROGRESS"
    AT_RISK = "AT_RISK"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class ReviewAssignmentStatus(StrEnum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    SUBMITTED = "SUBMITTED"
    OVERDUE = "OVERDUE"
    CANCELLED = "CANCELLED"


class ReviewAssignmentType(StrEnum):
    SELF = "SELF"
    MANAGER = "MANAGER"
    PEER = "PEER"


class FeedbackRequestStatus(StrEnum):
    REQUESTED = "REQUESTED"
    ACCEPTED = "ACCEPTED"
    DECLINED = "DECLINED"
    SUBMITTED = "SUBMITTED"
    EXPIRED = "EXPIRED"


class CalibrationSessionStatus(StrEnum):
    DRAFT = "DRAFT"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"


class IntegrationType(StrEnum):
    HRIS = "HRIS"
    ATS = "ATS"
    PAYROLL = "PAYROLL"
    SSO = "SSO"


class IntegrationDirection(StrEnum):
    IMPORT = "IMPORT"
    EXPORT = "EXPORT"
    BIDIRECTIONAL = "BIDIRECTIONAL"


class IntegrationJobStatus(StrEnum):
    QUEUED = "QUEUED"
    PROCESSING = "PROCESSING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    RETRY_REQUIRED = "RETRY_REQUIRED"


class AuditAction(StrEnum):
    EMPLOYEE_CREATED = "EMPLOYEE_CREATED"
    EMPLOYEE_UPDATED = "EMPLOYEE_UPDATED"
    SELF_REVIEW_SUBMITTED = "SELF_REVIEW_SUBMITTED"
    INTEGRATION_JOB_QUEUED = "INTEGRATION_JOB_QUEUED"
    INTEGRATION_JOB_RETRIED = "INTEGRATION_JOB_RETRIED"
    INTEGRATION_JOB_PROCESSED = "INTEGRATION_JOB_PROCESSED"


class IntegrationLogLevel(StrEnum):
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
