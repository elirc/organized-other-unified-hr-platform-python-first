# Auth And Permissions

## Session Resolution

Session resolution is centralized in `backend/app/core/auth.py`.

Ordered path:

1. FastAPI injects headers into `get_actor_context`.
2. `get_actor_context` uses `AuthRepository` from `backend/app/repositories/auth_repository.py`.
3. The repository loads `User`, `Tenant`, and the matching `TenantMembership`.
4. `get_actor_context` returns an `ActorContext` with `user`, `tenant`, and optional `membership`.

Headers used:

- `x-demo-user-id`
- `x-demo-tenant-id`

Why this matters: services do not trust raw headers. They operate on a typed actor object that was resolved against the database.

## Platform Roles vs Tenant Roles

The separation lives in `backend/app/core/enums.py` and `backend/app/core/permissions.py`.

- Platform roles: `PlatformRole`
  - `PLATFORM_ADMIN`
  - `PLATFORM_SUPPORT`
  - `NONE`
- Tenant roles: `TenantRole`
  - `TENANT_ADMIN`
  - `HR_ADMIN`
  - `MANAGER`
  - `EMPLOYEE`
  - `INTEGRATION_ADMIN`

The main guard helpers are:

- `require_platform_role`
- `require_tenant_role`
- `require_employee_link`

## Where Permission Checks Actually Happen

- Employees
  - `EmployeeService.list_employees`
  - `EmployeeService.get_employee`
  - `EmployeeService.create_employee`
  - `EmployeeService.update_employee`
- Reviews
  - `ReviewService.list_cycles`
  - `ReviewService.submit_self_review`
- Integrations
  - `IntegrationService._require_integration_read`
  - `IntegrationService._require_integration_write`

The routes in `backend/app/api/routes/*.py` do not make business-rule decisions. They only call the services.

## Tenant Scoping

Tenant scoping lives in repository queries:

- `EmployeeRepository.get_by_id`
- `EmployeeRepository.list_by_tenant`
- `ReviewRepository.get_cycle`
- `ReviewRepository.get_assignment`
- `IntegrationRepository.get_config`
- `IntegrationRepository.get_job`
- `IntegrationRepository.list_processible_jobs`

Each of those methods includes `tenant_id` in the query itself. That matters because it prevents cross-tenant rows from being loaded and then “filtered later.”

## Demo Auth Support

The demo session switcher uses:

- backend route: `backend/app/api/routes/demo.py`
- stable IDs: `backend/app/demo_data.py`
- demo seed records: `backend/app/seed.py`
