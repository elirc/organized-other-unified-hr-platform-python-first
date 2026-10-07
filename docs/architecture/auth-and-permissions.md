# Auth And Permissions

## Session Resolution

Session resolution is centralized in `backend/app/core/auth.py`.

Ordered path:

1. FastAPI injects headers into `get_actor_context` (`auth.py:41-45`). Both headers are declared `Header(...)`, so a missing header fails request validation with a 422 before any of this code runs.
2. `get_actor_context` uses `AuthRepository` from `backend/app/repositories/auth_repository.py` (`auth.py:48`).
3. The repository loads `User` (`auth.py:49-51`, 401 if unknown), `Tenant` (`:53-55`, 401 if unknown), and the matching **active** `TenantMembership` (`:57`; the `is_active` filter is in `auth_repository.py:24-31`).
4. If there is no membership and the user has no platform role, the request stops with 403 (`auth.py:59-60`).
5. `get_actor_context` returns an `ActorContext` with `user`, `tenant`, and optional `membership` (`:64`). The dataclass (`:20-38`) adds three convenience properties: `platform_role`, `tenant_role` (or `None`), and `employee_id` (or `None`).

Headers used:

- `x-demo-user-id`
- `x-demo-tenant-id`

Why this matters: services do not trust raw headers. They operate on a typed actor object that was resolved against the database.

What it does **not** do: prove who the caller is. The user ID is itself a header, so this is identification, not authentication. Anyone who knows (or guesses) a user's UUID can act as that user. The seeded IDs are sequential and published by `GET /api/demo/session-options`, which needs no headers at all (`backend/app/api/routes/demo.py:26-66`).

## Platform Roles vs Tenant Roles

The separation lives in `backend/app/core/enums.py` and `backend/app/core/permissions.py`.

- Platform roles: `PlatformRole` (`enums.py:11-14`), stored on `User.platform_role`
  - `PLATFORM_ADMIN`
  - `PLATFORM_SUPPORT`
  - `NONE`
- Tenant roles: `TenantRole` (`enums.py:17-22`), stored on `TenantMembership.tenant_role`
  - `TENANT_ADMIN`
  - `HR_ADMIN`
  - `MANAGER`
  - `EMPLOYEE`
  - `INTEGRATION_ADMIN`

The main guard helpers (`permissions.py`):

- `require_platform_role` (`:15-19`) — defined but **not called anywhere**; services compare `actor.platform_role` inline instead.
- `require_tenant_role` (`:22-26`) — 403 unless there is a membership *and* its role is in the allowed set. A platform user with no membership always fails it.
- `require_employee_link` (`:29-34`) — 403 unless the membership points at an `Employee`; returns that employee's ID.

## Where Permission Checks Actually Happen

- Employees (`backend/app/services/employee_service.py`)
  - `EmployeeService.list_employees` (`:23-26`)
  - `EmployeeService.get_employee` (`:28-40`)
  - `EmployeeService.create_employee` (`:42-57`)
  - `EmployeeService.update_employee` (`:59-81`)
- Reviews (`backend/app/services/review_service.py`)
  - `ReviewService.list_cycles` (`:32-39`)
  - `ReviewService.submit_self_review` (`:41-85`)
- Integrations (`backend/app/services/integration_service.py`)
  - `IntegrationService._require_integration_read` (`:91-94`)
  - `IntegrationService._require_integration_write` (`:96-99`)

The routes in `backend/app/api/routes/*.py` do not make business-rule decisions. They only resolve the actor, build the service, call it, and serialize the result.

## The effective permission matrix

Derived from the service code above. "Own" means the employee record linked to the caller's membership.

| Action | Platform admin (no membership) | Platform support (no membership) | Tenant admin | HR admin | Manager | Employee | Integration admin |
|---|---|---|---|---|---|---|---|
| List employees | yes | yes | yes | yes | yes | no | no |
| Get one employee | yes | yes | yes | yes | yes | own only | own only |
| Create / update employee | no | no | yes | yes | no | no | no |
| List review cycles | yes | yes | yes | yes | yes | yes | **no** |
| Submit self review | no (no employee link) | no | own assignment | own assignment | own assignment | own assignment | own assignment |
| Read integration configs / jobs | yes | yes | yes | yes | no | no | yes |
| Queue / retry / process jobs | yes | no | yes | yes | no | no | yes |

Things the table makes visible:

- **Compensation is readable by every manager for every employee in the tenant.** `EmployeeRead` includes `compensation_amount` and `compensation_currency` (`backend/app/schemas/employee.py:58-59`), and `list_employees` admits `MANAGER` with no filter to their reports (`employee_service.py:24-26`). Maya the manager sees Harper's (HR) and Isa's (People org) salaries, although neither reports to her.
- **Platform support can read salaries too**, in any tenant, without a membership (`employee_service.py:24`, `:33-34`).
- **Platform admin can write integration jobs in any tenant** (`integration_service.py:97-98`) but cannot create employees there. The job then has `requested_by_membership_id = None` (`:50`) and the audit row has `actor_membership_id = None` (`audit_service.py:30`), so the tenant's audit trail shows a user who is not a member.
- **Integration admins cannot list review cycles**, although every other tenant role can (`review_service.py:35-38`). That may be intended; nothing documents it.

## Tenant Scoping

Tenant scoping lives in repository queries:

- `EmployeeRepository.get_by_id` (`employee_repository.py:22-25`)
- `EmployeeRepository.list_by_tenant` (`:18-20`)
- `EmployeeRepository.get_org_unit` (`:27-29`)
- `ReviewRepository.get_cycle` (`review_repository.py:22-24`)
- `ReviewRepository.get_assignment` (`:26-32`) — also filters by `review_cycle_id`, so an assignment from another cycle is a 404
- `ReviewRepository.get_response_for_assignment` (`:34-39`)
- `IntegrationRepository.get_config` (`integration_repository.py:23-28`)
- `IntegrationRepository.get_job` (`:34-36`)
- `IntegrationRepository.list_logs_for_job` (`:38-44`)
- `IntegrationRepository.list_processible_jobs` (`:46-56`)

Each of those methods includes `tenant_id` in the query itself. That matters because it prevents cross-tenant rows from being loaded and then "filtered later." A cross-tenant ID therefore produces the same 404 as a nonexistent one, which also avoids confirming that the ID exists elsewhere (`backend/tests/test_api.py:57-65` checks this for employees).

Where scoping is **not** in the query:

- `AuthRepository.get_user` and `get_tenant` use `session.get` by primary key (`auth_repository.py:18-22`). That is correct — users and tenants are global — but it is the one place a new developer might copy the pattern into tenant-owned data.
- Write paths rely on the service setting `tenant_id=actor.tenant.id` when constructing rows (`employee_service.py:46`, `integration_service.py:48`, `review_service.py:63`, `audit_service.py:28`). Nothing at the database level stops a row whose `tenant_id` disagrees with its parent's (for example a `ReviewAssignment` pointing at another tenant's `Employee`). Composite foreign keys that include `tenant_id` would close that gap.

## Demo Auth Support

The demo session switcher uses:

- backend route: `backend/app/api/routes/demo.py` (six fixed options, lines 28-65)
- stable IDs: `backend/app/demo_data.py`
- demo seed records: `backend/app/seed.py` (memberships at lines 174-180)
- frontend: `frontend/src/hooks/use-demo-session.tsx` keeps the chosen option, and `frontend/src/lib/api.ts:41-46` attaches the two headers to every request

## Review findings

Checked by reading the code; none was run.

1. **Identity is client-asserted** (see Session Resolution). The tenant check is real; the user check is not.
2. **Managers see all compensation in their tenant** (see the matrix). For an HRIS this is usually a data-protection issue, not a style choice.
3. **`require_platform_role` is dead code**, and the inline platform checks differ per service: reads admit admin and support; review listing admits *any* non-`NONE` platform role (`review_service.py:33`); integration writes admit only admin. One helper per policy would make these differences deliberate and greppable.
4. **Membership drift is unchecked.** `TenantMembership.employee_id` is not required to point at an employee of the same tenant, and nothing re-validates it. The model's own note (`backend/app/models/tenant.py:50-51`) calls this out.
5. **Deactivating a membership does not lock out a platform user.** An inactive membership is simply not found (`auth_repository.py:29`), so a platform admin or support user falls back to platform access in that tenant (`auth.py:59`).

## Exercises

Each has a **Goal** and a **Check** you can observe. Use the seeded IDs from the main README.

1. **Walk the 403 paths.**
   *Goal:* predict the status for: Eli (employee) `GET /api/employees`; Eli `GET /api/employees/<Eli's employee id …0403>`; Isa (integration admin) `GET /api/review-cycles`; Beta HR admin with the Alpha tenant header.
   *Check:* 403, 200, 403, 403 — the last one comes from `auth.py:59-60` ("User is not a member of the requested tenant"), not from a service.
2. **Confirm the compensation exposure.**
   *Goal:* as Maya (manager), call `GET /api/employees`.
   *Check:* the response contains four employees, including `compensation_amount` for "HR Business Partner" and "HR Systems Analyst", neither of whom has `manager_id` set to Maya's employee.
3. **Scope managers to their reports.**
   *Goal:* change `list_employees` so a `MANAGER` only receives employees whose `manager_id` is their own `employee_id` (plus themselves), and strip compensation for managers.
   *Check:* Maya's list contains exactly two rows (herself and "Software Engineer II"), and no row in her response has a non-null `compensation_amount`; Harper's list is unchanged.
4. **Write the missing tests.**
   *Goal:* add route tests for one row of the matrix per column, starting with "platform admin can queue a job in Alpha" and "integration admin cannot list review cycles".
   *Check:* both pass against the current code, and each fails if you remove the corresponding branch in the service.
