# Concepts Demonstrated

Each concept lists where it lives, how far the code takes it, and one way to see it for yourself. Line numbers refer to this snapshot; paths are under `backend/`.

- Explicit multi-tenancy
  - `app/core/auth.py:41-64` resolves the tenant once per request.
  - `app/repositories/*_repository.py` put `tenant_id` in every tenant-owned `WHERE` clause (for example `employee_repository.py:24`).
  - demonstrated by `tests/test_api.py::test_cross_tenant_employee_detail_is_not_visible` (`:57-65`) and `::test_employee_list_is_tenant_scoped` (`:68-78`)
  - How far it goes: reads are scoped in the query; writes rely on services setting `tenant_id` from the actor. The database does not stop a row from referencing another tenant's row.
  - See it: call `GET /api/employees/<an Alpha employee id>` with Beta headers and get 404, not 403.

- Centralized RBAC
  - `app/core/permissions.py` (`require_tenant_role` `:22-26`, `require_employee_link` `:29-34`)
  - consumed by `EmployeeService`, `ReviewService`, and `IntegrationService`
  - How far it goes: tenant-role checks are centralized; platform-role checks are written inline in each service, and `require_platform_role` (`:15-19`) is never called. See [the permission matrix](../architecture/auth-and-permissions.md#the-effective-permission-matrix).
  - See it: `grep -rn "require_platform_role" backend/app` finds only its definition.

- API-boundary validation with Pydantic
  - `app/schemas/employee.py` (lengths, `EmailStr`, `ge=0` on compensation, 3-letter currency)
  - `app/schemas/review.py` (non-empty `responses` dict with restricted value types, `:26-28`)
  - `app/schemas/integration.py` (`limit` between 1 and 50, `:64-65`)
  - Invalid bodies become a 422 envelope through `app/main.py:26-28`.
  - How far it goes: `EmployeeUpdate` (`schemas/employee.py:31-42`) lets every field be explicitly `null`, including NOT NULL columns, and `IntegrationJobCreate.payload` is an untyped `dict` (`:45`) — which is how the `force_fail` debug flag gets in.
  - See it: `tests/test_api.py:39-54` posts `"email": "not-an-email"` and expects 422.

- Service-layer business rules
  - employee same-tenant reference checks in `EmployeeService._validate_same_tenant_refs` (`employee_service.py:83-104`)
  - self-review state checks in `ReviewService.submit_self_review` (`review_service.py:41-85`)
  - retry transition checks in `IntegrationService.retry_job` (`integration_service.py:67-85`)
  - How far it goes: the employee checks stop at self-management (no deeper cycle detection); the review service only ever checks for `SELF_REVIEW` cycles; retry only accepts `FAILED`/`RETRY_REQUIRED`, and nothing sets `FAILED`.

- Repository-layer query boundaries
  - `EmployeeRepository.get_by_id` (`employee_repository.py:22-25`)
  - `ReviewRepository.get_assignment` (`review_repository.py:26-32`) — scoped by tenant *and* cycle
  - `IntegrationRepository.list_processible_jobs` (`integration_repository.py:46-56`)
  - Repositories also own `flush()` and `commit()`, so the transaction boundary is visible in each service method.

- Audit logging as an explicit write-side responsibility
  - `app/services/audit_service.py:18-36`
  - call sites: `employee_service.py:49-55` and `:73-79`, `review_service.py:72-78`, `integration_service.py:57-63` and `:77-83`, `app/jobs/integration_processor.py:48-54`
  - How far it goes: every write path that exists records an audit row in the same transaction, but there is no API to read audit logs, and employee updates record only the *names* of changed fields, not old and new values (`employee_service.py:78`).

- Worker seam without a real queue yet
  - `app/jobs/integration_processor.py` (no FastAPI imports; takes a repository, an audit service and an actor)
  - route entry in `app/api/routes/integration_ops.py:78-86`
  - How far it goes: processing is synchronous inside the request and commits once per batch; there is no locking or claim step (the note at `integration_processor.py:70-71` says so).

- Reusable demo data for local dev and tests
  - `app/demo_data.py` (stable user and tenant IDs)
  - `app/seed.py` (`seed_demo_data`, `:77-301`)
  - `tests/conftest.py:35-43` seeds the same data into an in-memory SQLite database for each test
  - How far it goes: dev and tests share data, but not a database engine — dev is PostgreSQL, tests are SQLite.

## Check yourself

**Goal:** for each concept above, find one line you could delete that would make a test in `tests/test_api.py` fail, and one you could delete that would not.

**Check:** for multi-tenancy, deleting `Employee.tenant_id == tenant_id` from `get_by_id` breaks `test_cross_tenant_employee_detail_is_not_visible`; deleting the `tenant_id` filter from `IntegrationRepository.get_config` breaks nothing, because no test queues a job with another tenant's config. Every "breaks nothing" you find is a missing test.
