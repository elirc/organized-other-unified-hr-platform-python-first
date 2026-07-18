# Domain Model

The ORM model layer lives in `backend/app/models/` and is grouped by domain instead of by table type.

## Tenancy and Identity

- `backend/app/models/tenant.py`
  - `Tenant`
  - `User`
  - `TenantMembership`

Important note: `TenantMembership` is the tenant-scoped auth anchor. It links a `User` to a `Tenant`, carries the tenant role, and optionally links the actor to an `Employee`. A junior engineer often treats membership as an afterthought, but it is the object that lets `backend/app/core/auth.py` produce a real `ActorContext`.

## HRIS

- `backend/app/models/employee.py`
  - `OrgUnit`
  - `Employee`

Key relationships:

- `Employee.manager_id` is a self-reference.
- `Employee.org_unit_id` points to `OrgUnit`.
- Both are valid only inside the same tenant, and that rule is enforced in `EmployeeService._validate_same_tenant_refs` in `backend/app/services/employee_service.py`.

## Performance

- `backend/app/models/review.py`
  - `ReviewCycle`
  - `Goal`
  - `ReviewAssignment`
  - `ReviewResponse`
  - `FeedbackRequest`
  - `CalibrationSession`

Key workflow objects:

- `ReviewCycle.status` controls whether self review submission is allowed.
- `ReviewAssignment.status` prevents invalid transition jumps.
- `ReviewResponse` is a write-once child for a submission path.

## Integrations and Ops

- `backend/app/models/integration.py`
  - `IntegrationConfig`
  - `MappingRule`
  - `IntegrationJob`
  - `IntegrationLog`

Operational pattern:

- Configs and rules describe integration behavior.
- Jobs move through explicit statuses.
- Logs capture support/debug history.
- Processing stays outside route handlers in `backend/app/jobs/integration_processor.py`.

## Compliance and Observability

- `backend/app/models/audit.py`
  - `AuditLog`

Audit writes are explicit from services like `AuditService.record` in `backend/app/services/audit_service.py`, plus the write-side methods in `EmployeeService`, `ReviewService`, `IntegrationService`, and `IntegrationProcessor`.

## Enum Catalog

All shared enums live in `backend/app/core/enums.py`.

- platform roles: `PlatformRole`
- tenant roles: `TenantRole`
- employment status: `EmploymentStatus`
- review cycle status: `ReviewCycleStatus`
- review assignment status/type: `ReviewAssignmentStatus`, `ReviewAssignmentType`
- goal status: `GoalStatus`
- feedback request status: `FeedbackRequestStatus`
- integration type/direction: `IntegrationType`, `IntegrationDirection`
- integration job status: `IntegrationJobStatus`
- audit actions: `AuditAction`
