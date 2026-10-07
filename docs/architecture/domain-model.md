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

## Line-level reference

| Model | File:line | Constraints that matter |
|---|---|---|
| `Tenant` | `tenant.py:15-21` | `name` and `slug` unique (`:18-19`) |
| `User` | `tenant.py:24-31` | `email` unique (`:27`); `platform_role` defaults to `NONE` (`:29`) |
| `TenantMembership` | `tenant.py:34-51` | unique `(user_id, tenant_id)` (`:37`); `employee_id` nullable (`:42`); `is_active` (`:44`) |
| `OrgUnit` | `employee.py:17-25` | self-referencing `parent_id` (`:23`); `(tenant_id, name)` indexed but **not** unique (`:19`) |
| `Employee` | `employee.py:28-53` | unique `(tenant_id, email)` and `(tenant_id, external_id)` (`:30-33`); `manager_id` self-reference (`:41`) |
| `ReviewCycle` | `review.py:24-32` | `status` defaults to `DRAFT` (`:30`) |
| `Goal` | `review.py:35-45` | — |
| `ReviewAssignment` | `review.py:48-58` | `assignment_type` required; `status` defaults to `PENDING` |
| `ReviewResponse` | `review.py:61-69` | unique `(tenant_id, review_assignment_id)` (`:63`) — at most one response per assignment |
| `FeedbackRequest` | `review.py:72-81` | — |
| `CalibrationSession` | `review.py:84-94` | — |
| `IntegrationConfig` | `integration.py:17-26` | unique `(tenant_id, name)` (`:19`) |
| `MappingRule` | `integration.py:29-38` | — |
| `IntegrationJob` | `integration.py:41-53` | `attempts` defaults to 0; `(tenant_id, status)` indexed for the processor's query |
| `IntegrationLog` | `integration.py:56-64` | `(integration_job_id, created_at)` indexed |
| `AuditLog` | `audit.py:15-25` | `tenant_id` and `actor_membership_id` nullable; `(tenant_id, entity_type, entity_id)` indexed |

Every model gets a 36-character string UUID primary key and timezone-aware `created_at`/`updated_at` from the mixins in `backend/app/db/base.py:25-35`. All 16 tables are created by the single migration `backend/alembic/versions/c48749a6f9bb_initial_schema.py` (`upgrade`, line 12 onward), and `backend/app/models/all_models.py` imports every model so Alembic's metadata sees them.

## What the code actually uses

Not every model is wired to behaviour yet:

| Model | Read by a service? | Written by a service? |
|---|---|---|
| `Tenant`, `User`, `TenantMembership` | yes (`auth_repository.py`) | seed only |
| `OrgUnit` | yes, only to validate `org_unit_id` (`employee_repository.py:27-29`) | seed only |
| `Employee` | yes | yes |
| `ReviewCycle` | yes | seed only (and one test) |
| `ReviewAssignment` | yes | status only, on self-review submit (`review_service.py:69`) |
| `ReviewResponse` | yes (duplicate check) | yes |
| `Goal`, `FeedbackRequest`, `CalibrationSession` | **no** | seed only |
| `IntegrationConfig` | yes | seed only |
| `MappingRule` | **no** | seed only |
| `IntegrationJob`, `IntegrationLog` | yes | yes |
| `AuditLog` | **no** (there is no audit read API) | yes |

So "goal status", "feedback request status" and "calibration session status" in the enum catalog below describe data shape only; there are no transitions to enforce yet. The same goes for most of `ReviewCycleStatus`: the only rule in code is "self review requires `SELF_REVIEW`" (`review_service.py:46-47`). Nothing moves a cycle between states, and `ReviewAssignmentStatus.IN_PROGRESS`, `OVERDUE` and `CANCELLED` are never set. In `IntegrationJobStatus`, `FAILED` is accepted by `retry_job` but nothing ever sets it.

## Review findings

Checked by reading the code; none was run.

1. **Manager cycles are only blocked one level deep.** `_validate_same_tenant_refs` rejects an employee managing themselves (`employee_service.py:95-96`) but not A→B→A. The in-code note at `:103-104` acknowledges it. The same is true for `OrgUnit.parent_id`, which has no validation at all because there is no org-unit API.
2. **Tenant consistency between rows is a service convention, not a database rule.** For example, `ReviewAssignment.subject_employee_id` (`review.py:54`) can point at an employee of a different tenant than the assignment; only the code that creates rows prevents it. Today only the seed creates assignments.
3. **`compensation_amount` is typed `float | None` but stored as `Numeric(12, 2)`** (`employee.py:44`). SQLAlchemy returns `Decimal` for `Numeric`, and the API schemas use `Decimal` (`schemas/employee.py:25`, `:58`), so the annotation is the only part that is wrong — but it is the part a reader trusts.
4. **No date-range validation.** `start_date` and `end_date` on `Employee` and `ReviewCycle` are independent nullable dates; an employee can end before they start (`schemas/employee.py:27-28`, `:41-42`).
5. **`AuditLog.details` stores the email address of every created employee** (`employee_service.py:54`). Audit tables are usually kept longer than the rows they describe, so this is personal data with a longer retention than the employee record itself.

## Exercises

Each has a **Goal** and a **Check** you can observe.

1. **Read the constraints from the database, not the models.**
   *Goal:* after `alembic upgrade head` against the Compose PostgreSQL, list the unique indexes with `\di` in `psql` (or `SELECT indexname FROM pg_indexes WHERE indexdef LIKE '%UNIQUE%'`).
   *Check:* you find `ix_employees_tenant_email`, `ix_employees_tenant_external_id`, `ix_responses_tenant_assignment`, `ix_integration_configs_tenant_name` and `ix_memberships_user_tenant`, matching the table above.
2. **Block indirect manager cycles.**
   *Goal:* extend `_validate_same_tenant_refs` to walk up the proposed manager's chain (tenant-scoped, with a depth limit) and reject the update if it reaches the employee being edited.
   *Check:* as Harper, `PATCH` Maya (`…0402`) with `"manager_id": "…0403"` (Eli, who reports to Maya) returns 400; patching Maya's manager to Harper (`…0401`) still returns 200.
3. **Give one modelled feature an API.**
   *Goal:* add `GET /api/goals` for the caller's own goals (employee-linked), following the route → service → repository pattern with a `tenant_id` filter.
   *Check:* as Eli, the response contains the one seeded goal (`…0506`); as Beta HR admin, it is an empty list.
