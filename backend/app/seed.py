"""Reusable demo seed logic for local development and tests.

This file is called by the seed script and test fixtures.
It calls ORM models directly to build a stable, realistic demo dataset.
A junior engineer often writes one-off seed scripts that tests cannot reuse, which creates drift between demo behavior and test behavior.
"""

from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.enums import (
    AuditAction,
    EmploymentStatus,
    FeedbackRequestStatus,
    GoalStatus,
    IntegrationDirection,
    IntegrationJobStatus,
    IntegrationLogLevel,
    IntegrationType,
    PlatformRole,
    ReviewAssignmentStatus,
    ReviewAssignmentType,
    ReviewCycleStatus,
    TenantRole,
)
from app.db.base import Base
from app.demo_data import (
    TENANT_ALPHA_ID,
    TENANT_BETA_ID,
    USER_ALPHA_EMPLOYEE_ID,
    USER_ALPHA_HR_ID,
    USER_ALPHA_INTEGRATION_ID,
    USER_ALPHA_MANAGER_ID,
    USER_BETA_HR_ID,
    USER_PLATFORM_ADMIN_ID,
)
from app.models.audit import AuditLog
from app.models.employee import Employee, OrgUnit
from app.models.integration import IntegrationConfig, IntegrationJob, IntegrationLog, MappingRule
from app.models.review import CalibrationSession, FeedbackRequest, Goal, ReviewAssignment, ReviewCycle
from app.models.tenant import Tenant, TenantMembership, User

ALPHA_ENGINEERING_ORG_ID = "00000000-0000-0000-0000-000000000301"
ALPHA_PEOPLE_ORG_ID = "00000000-0000-0000-0000-000000000302"
BETA_PEOPLE_ORG_ID = "00000000-0000-0000-0000-000000000303"

ALPHA_HR_EMPLOYEE_ID = "00000000-0000-0000-0000-000000000401"
ALPHA_MANAGER_EMPLOYEE_ID = "00000000-0000-0000-0000-000000000402"
ALPHA_EMPLOYEE_EMPLOYEE_ID = "00000000-0000-0000-0000-000000000403"
ALPHA_INTEGRATION_EMPLOYEE_ID = "00000000-0000-0000-0000-000000000404"
BETA_HR_EMPLOYEE_ID = "00000000-0000-0000-0000-000000000405"

ALPHA_REVIEW_CYCLE_ID = "00000000-0000-0000-0000-000000000501"
ALPHA_SELF_ASSIGNMENT_ID = "00000000-0000-0000-0000-000000000502"
ALPHA_MANAGER_ASSIGNMENT_ID = "00000000-0000-0000-0000-000000000503"
ALPHA_FEEDBACK_REQUEST_ID = "00000000-0000-0000-0000-000000000504"
ALPHA_CALIBRATION_ID = "00000000-0000-0000-0000-000000000505"
ALPHA_GOAL_ID = "00000000-0000-0000-0000-000000000506"

ALPHA_INTEGRATION_CONFIG_ID = "00000000-0000-0000-0000-000000000601"
ALPHA_MAPPING_RULE_ID = "00000000-0000-0000-0000-000000000602"
ALPHA_QUEUED_JOB_ID = "00000000-0000-0000-0000-000000000603"
ALPHA_RETRY_JOB_ID = "00000000-0000-0000-0000-000000000604"
ALPHA_RETRY_LOG_ID = "00000000-0000-0000-0000-000000000605"


def reset_database(session: Session) -> None:
    """Drop and recreate all tables for local demo use."""

    engine = session.get_bind()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def seed_demo_data(session: Session) -> None:
    """Insert stable demo data for two tenants and several roles."""

    tenants = [
        Tenant(id=TENANT_ALPHA_ID, name="Acme Health", slug="acme-health"),
        Tenant(id=TENANT_BETA_ID, name="Beta Manufacturing", slug="beta-manufacturing"),
    ]

    users = [
        User(id=USER_PLATFORM_ADMIN_ID, email="platform.admin@example.com", full_name="Platform Admin", platform_role=PlatformRole.PLATFORM_ADMIN),
        User(id=USER_ALPHA_HR_ID, email="harper.hr@acme.test", full_name="Harper HR", platform_role=PlatformRole.NONE),
        User(id=USER_ALPHA_MANAGER_ID, email="maya.manager@acme.test", full_name="Maya Manager", platform_role=PlatformRole.NONE),
        User(id=USER_ALPHA_EMPLOYEE_ID, email="eli.employee@acme.test", full_name="Eli Employee", platform_role=PlatformRole.NONE),
        User(id=USER_ALPHA_INTEGRATION_ID, email="isa.integrations@acme.test", full_name="Isa Integrations", platform_role=PlatformRole.NONE),
        User(id=USER_BETA_HR_ID, email="bianca.hr@beta.test", full_name="Bianca Beta HR", platform_role=PlatformRole.NONE),
    ]

    org_units = [
        OrgUnit(id=ALPHA_ENGINEERING_ORG_ID, tenant_id=TENANT_ALPHA_ID, name="Engineering"),
        OrgUnit(id=ALPHA_PEOPLE_ORG_ID, tenant_id=TENANT_ALPHA_ID, name="People"),
        OrgUnit(id=BETA_PEOPLE_ORG_ID, tenant_id=TENANT_BETA_ID, name="People"),
    ]

    employees = [
        Employee(
            id=ALPHA_HR_EMPLOYEE_ID,
            tenant_id=TENANT_ALPHA_ID,
            external_id="ALPHA-EMP-001",
            first_name="Harper",
            last_name="HR",
            email="harper.hr@acme.test",
            title="HR Business Partner",
            org_unit_id=ALPHA_PEOPLE_ORG_ID,
            employment_status=EmploymentStatus.ACTIVE,
            compensation_amount=Decimal("145000.00"),
            compensation_currency="USD",
            start_date=date(2021, 3, 1),
        ),
        Employee(
            id=ALPHA_MANAGER_EMPLOYEE_ID,
            tenant_id=TENANT_ALPHA_ID,
            external_id="ALPHA-EMP-002",
            first_name="Maya",
            last_name="Manager",
            email="maya.manager@acme.test",
            title="Engineering Manager",
            org_unit_id=ALPHA_ENGINEERING_ORG_ID,
            employment_status=EmploymentStatus.ACTIVE,
            compensation_amount=Decimal("175000.00"),
            compensation_currency="USD",
            start_date=date(2020, 7, 10),
        ),
        Employee(
            id=ALPHA_EMPLOYEE_EMPLOYEE_ID,
            tenant_id=TENANT_ALPHA_ID,
            external_id="ALPHA-EMP-003",
            first_name="Eli",
            last_name="Employee",
            email="eli.employee@acme.test",
            title="Software Engineer II",
            manager_id=ALPHA_MANAGER_EMPLOYEE_ID,
            org_unit_id=ALPHA_ENGINEERING_ORG_ID,
            employment_status=EmploymentStatus.ACTIVE,
            compensation_amount=Decimal("132000.00"),
            compensation_currency="USD",
            start_date=date(2022, 5, 16),
        ),
        Employee(
            id=ALPHA_INTEGRATION_EMPLOYEE_ID,
            tenant_id=TENANT_ALPHA_ID,
            external_id="ALPHA-EMP-004",
            first_name="Isa",
            last_name="Integrations",
            email="isa.integrations@acme.test",
            title="HR Systems Analyst",
            org_unit_id=ALPHA_PEOPLE_ORG_ID,
            employment_status=EmploymentStatus.ACTIVE,
            compensation_amount=Decimal("128000.00"),
            compensation_currency="USD",
            start_date=date(2023, 1, 9),
        ),
        Employee(
            id=BETA_HR_EMPLOYEE_ID,
            tenant_id=TENANT_BETA_ID,
            external_id="BETA-EMP-001",
            first_name="Bianca",
            last_name="Beta",
            email="bianca.hr@beta.test",
            title="HR Lead",
            org_unit_id=BETA_PEOPLE_ORG_ID,
            employment_status=EmploymentStatus.ACTIVE,
            compensation_amount=Decimal("140000.00"),
            compensation_currency="USD",
            start_date=date(2021, 6, 7),
        ),
    ]

    memberships = [
        TenantMembership(id="00000000-0000-0000-0000-000000000701", user_id=USER_ALPHA_HR_ID, tenant_id=TENANT_ALPHA_ID, employee_id=ALPHA_HR_EMPLOYEE_ID, tenant_role=TenantRole.HR_ADMIN),
        TenantMembership(id="00000000-0000-0000-0000-000000000702", user_id=USER_ALPHA_MANAGER_ID, tenant_id=TENANT_ALPHA_ID, employee_id=ALPHA_MANAGER_EMPLOYEE_ID, tenant_role=TenantRole.MANAGER),
        TenantMembership(id="00000000-0000-0000-0000-000000000703", user_id=USER_ALPHA_EMPLOYEE_ID, tenant_id=TENANT_ALPHA_ID, employee_id=ALPHA_EMPLOYEE_EMPLOYEE_ID, tenant_role=TenantRole.EMPLOYEE),
        TenantMembership(id="00000000-0000-0000-0000-000000000704", user_id=USER_ALPHA_INTEGRATION_ID, tenant_id=TENANT_ALPHA_ID, employee_id=ALPHA_INTEGRATION_EMPLOYEE_ID, tenant_role=TenantRole.INTEGRATION_ADMIN),
        TenantMembership(id="00000000-0000-0000-0000-000000000705", user_id=USER_BETA_HR_ID, tenant_id=TENANT_BETA_ID, employee_id=BETA_HR_EMPLOYEE_ID, tenant_role=TenantRole.HR_ADMIN),
    ]

    review_cycle = ReviewCycle(
        id=ALPHA_REVIEW_CYCLE_ID,
        tenant_id=TENANT_ALPHA_ID,
        name="FY2026 Mid-Year Review",
        status=ReviewCycleStatus.SELF_REVIEW,
        start_date=date(2026, 3, 1),
        end_date=date(2026, 5, 31),
    )
    goal = Goal(
        id=ALPHA_GOAL_ID,
        tenant_id=TENANT_ALPHA_ID,
        employee_id=ALPHA_EMPLOYEE_EMPLOYEE_ID,
        review_cycle_id=ALPHA_REVIEW_CYCLE_ID,
        title="Raise platform test coverage in integration flows",
        description="Expand route-level and service-level tests around retry and audit behavior.",
        status=GoalStatus.IN_PROGRESS,
        due_date=date(2026, 5, 15),
    )
    assignments = [
        ReviewAssignment(
            id=ALPHA_SELF_ASSIGNMENT_ID,
            tenant_id=TENANT_ALPHA_ID,
            review_cycle_id=ALPHA_REVIEW_CYCLE_ID,
            subject_employee_id=ALPHA_EMPLOYEE_EMPLOYEE_ID,
            reviewer_employee_id=ALPHA_EMPLOYEE_EMPLOYEE_ID,
            assignment_type=ReviewAssignmentType.SELF,
            status=ReviewAssignmentStatus.PENDING,
            due_date=date(2026, 4, 20),
        ),
        ReviewAssignment(
            id=ALPHA_MANAGER_ASSIGNMENT_ID,
            tenant_id=TENANT_ALPHA_ID,
            review_cycle_id=ALPHA_REVIEW_CYCLE_ID,
            subject_employee_id=ALPHA_EMPLOYEE_EMPLOYEE_ID,
            reviewer_employee_id=ALPHA_MANAGER_EMPLOYEE_ID,
            assignment_type=ReviewAssignmentType.MANAGER,
            status=ReviewAssignmentStatus.PENDING,
            due_date=date(2026, 5, 3),
        ),
    ]
    feedback_request = FeedbackRequest(
        id=ALPHA_FEEDBACK_REQUEST_ID,
        tenant_id=TENANT_ALPHA_ID,
        review_cycle_id=ALPHA_REVIEW_CYCLE_ID,
        requester_employee_id=ALPHA_MANAGER_EMPLOYEE_ID,
        recipient_employee_id=ALPHA_HR_EMPLOYEE_ID,
        prompt="Please share observations on collaboration and delivery consistency.",
        status=FeedbackRequestStatus.REQUESTED,
    )
    calibration_session = CalibrationSession(
        id=ALPHA_CALIBRATION_ID,
        tenant_id=TENANT_ALPHA_ID,
        review_cycle_id=ALPHA_REVIEW_CYCLE_ID,
        name="Engineering Mid-Year Calibration",
    )

    integration_config = IntegrationConfig(
        id=ALPHA_INTEGRATION_CONFIG_ID,
        tenant_id=TENANT_ALPHA_ID,
        name="Acme Payroll Export",
        integration_type=IntegrationType.PAYROLL,
        direction=IntegrationDirection.EXPORT,
        base_settings={"destination": "demo-payroll", "schedule": "manual"},
    )
    mapping_rule = MappingRule(
        id=ALPHA_MAPPING_RULE_ID,
        tenant_id=TENANT_ALPHA_ID,
        integration_config_id=ALPHA_INTEGRATION_CONFIG_ID,
        source_field="employee.compensation_amount",
        target_field="salary.amount",
        transform_type="decimal_to_minor_units",
        is_required=True,
    )
    integration_jobs = [
        IntegrationJob(
            id=ALPHA_QUEUED_JOB_ID,
            tenant_id=TENANT_ALPHA_ID,
            integration_config_id=ALPHA_INTEGRATION_CONFIG_ID,
            requested_by_membership_id="00000000-0000-0000-0000-000000000704",
            status=IntegrationJobStatus.QUEUED,
            job_type="export_compensation",
            payload={"employee_ids": [ALPHA_EMPLOYEE_EMPLOYEE_ID]},
        ),
        IntegrationJob(
            id=ALPHA_RETRY_JOB_ID,
            tenant_id=TENANT_ALPHA_ID,
            integration_config_id=ALPHA_INTEGRATION_CONFIG_ID,
            requested_by_membership_id="00000000-0000-0000-0000-000000000704",
            status=IntegrationJobStatus.RETRY_REQUIRED,
            job_type="export_compensation",
            payload={"employee_ids": [ALPHA_EMPLOYEE_EMPLOYEE_ID], "force_fail": True},
            attempts=1,
            error_message="Upstream timeout during payroll export",
            last_run_at=datetime(2026, 4, 1, 16, 30, tzinfo=timezone.utc),
        ),
    ]
    integration_log = IntegrationLog(
        id=ALPHA_RETRY_LOG_ID,
        tenant_id=TENANT_ALPHA_ID,
        integration_job_id=ALPHA_RETRY_JOB_ID,
        level=IntegrationLogLevel.ERROR,
        message="Previous job attempt failed due to an upstream timeout.",
        details={"http_status": 504},
    )

    audit_log = AuditLog(
        id="00000000-0000-0000-0000-000000000801",
        tenant_id=TENANT_ALPHA_ID,
        actor_user_id=USER_ALPHA_HR_ID,
        actor_membership_id="00000000-0000-0000-0000-000000000701",
        action=AuditAction.EMPLOYEE_UPDATED,
        entity_type="employee",
        entity_id=ALPHA_EMPLOYEE_EMPLOYEE_ID,
        details={"seed_note": "Initial seeded audit event for demo history."},
    )

    session.add_all(tenants + users + org_units + employees + memberships)
    session.add_all([review_cycle, goal, feedback_request, calibration_session, integration_config, mapping_rule, integration_log, audit_log])
    session.add_all(assignments + integration_jobs)
    session.commit()

    # Senior note: seeded fixtures become product assumptions surprisingly fast.
    # Keep them realistic enough to teach with, but small enough that reviewers can still reason about them.
