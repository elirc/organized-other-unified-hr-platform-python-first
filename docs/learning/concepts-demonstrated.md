# Concepts Demonstrated

- Explicit multi-tenancy
  - `backend/app/core/auth.py`
  - `backend/app/repositories/*_repository.py`
  - demonstrated by `backend/tests/test_api.py::test_cross_tenant_employee_detail_is_not_visible`

- Centralized RBAC
  - `backend/app/core/permissions.py`
  - consumed by `EmployeeService`, `ReviewService`, and `IntegrationService`

- API-boundary validation with Pydantic
  - `backend/app/schemas/employee.py`
  - `backend/app/schemas/review.py`
  - `backend/app/schemas/integration.py`

- Service-layer business rules
  - employee same-tenant reference checks in `EmployeeService._validate_same_tenant_refs`
  - self-review state checks in `ReviewService.submit_self_review`
  - retry transition checks in `IntegrationService.retry_job`

- Repository-layer query boundaries
  - `EmployeeRepository.get_by_id`
  - `ReviewRepository.get_assignment`
  - `IntegrationRepository.list_processible_jobs`

- Audit logging as an explicit write-side responsibility
  - `backend/app/services/audit_service.py`
  - call sites in multiple services and in `backend/app/jobs/integration_processor.py`

- Worker seam without a real queue yet
  - `backend/app/jobs/integration_processor.py`
  - route entry in `backend/app/api/routes/integration_ops.py`

- Reusable demo data for local dev and tests
  - `backend/app/demo_data.py`
  - `backend/app/seed.py`
  - `backend/tests/conftest.py`
