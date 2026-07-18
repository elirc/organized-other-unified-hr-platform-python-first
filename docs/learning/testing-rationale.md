# Testing Rationale

The tests intentionally focus on boundary failures more than on raw CRUD success cases.

## Why These Test Categories

### Auth and permission enforcement

- `backend/tests/test_api.py::test_employee_role_cannot_create_employee`

Why: a corporate CRUD app fails badly when unauthorized writes are easy.

### Validation boundary rejection

- `backend/tests/test_api.py::test_employee_create_rejects_invalid_email_at_validation_boundary`

Why: malformed payloads should fail in the schema layer before business logic runs.

### Invalid state/status transitions

- `backend/tests/test_api.py::test_self_review_submission_rejects_invalid_cycle_state`
- `backend/tests/test_api.py::test_integration_retry_rejects_invalid_transition`

Why: workflow correctness is a core product requirement here, not a nice-to-have.

### Tenant isolation and cross-tenant rejection

- `backend/tests/test_api.py::test_cross_tenant_employee_detail_is_not_visible`
- `backend/tests/test_api.py::test_employee_list_is_tenant_scoped`

Why: this is the highest-risk bug class in a multi-tenant product.

### Worker-style processing seam

- `backend/tests/test_api.py::test_integration_job_process_updates_status_and_logs`

Why: the app needs to prove that job processing is real behavior, not just an empty placeholder.

## Why Route-Level Tests

Route-level tests verify more of the real system at once:

- dependency injection
- header-based session resolution
- Pydantic validation
- service-layer permission checks
- repository scoping
- response envelope shape

That is why `backend/tests/conftest.py` uses `httpx.AsyncClient` against the actual FastAPI app instead of testing only pure service functions.
