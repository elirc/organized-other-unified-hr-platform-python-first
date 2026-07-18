# Request Lifecycle

This document traces real backend flows through actual files and functions.

## Trace 1: `GET /api/employees`

1. `backend/app/main.py`
   - `create_app` registers `api_router`.
2. `backend/app/api/router.py`
   - routes `/api/employees` to `backend/app/api/routes/employees.py`.
3. `backend/app/api/routes/employees.py`
   - `list_employees` receives the request.
4. `backend/app/core/auth.py`
   - `get_actor_context` resolves `ActorContext`.
5. `backend/app/api/routes/employees.py`
   - `build_employee_service` constructs `EmployeeService`.
6. `backend/app/services/employee_service.py`
   - `list_employees` checks platform or tenant role access.
7. `backend/app/repositories/employee_repository.py`
   - `list_by_tenant` issues the tenant-scoped query.
8. `backend/app/api/routes/employees.py`
   - `EmployeeRead` serializes the ORM rows.
9. `backend/app/core/responses.py`
   - `success_response` wraps the payload as `{ "data": ... }`.

## Trace 2: `POST /api/review-cycles/{cycle_id}/submit-self-review`

1. `backend/app/api/routes/review_cycles.py`
   - `submit_self_review` receives the path param and Pydantic body.
2. `backend/app/schemas/review.py`
   - `SelfReviewSubmission` validates the request body.
3. `backend/app/core/auth.py`
   - `get_actor_context` resolves actor, tenant, and membership.
4. `backend/app/api/routes/review_cycles.py`
   - `build_review_service` constructs `ReviewService`.
5. `backend/app/services/review_service.py`
   - `submit_self_review` calls `require_employee_link`.
6. `backend/app/repositories/review_repository.py`
   - `get_cycle` loads the cycle with tenant scope.
7. `backend/app/services/review_service.py`
   - checks `ReviewCycle.status`.
8. `backend/app/repositories/review_repository.py`
   - `get_assignment` loads the tenant-scoped assignment.
9. `backend/app/services/review_service.py`
   - validates assignment type, subject ownership, and transition status.
10. `backend/app/repositories/review_repository.py`
    - `create_response` persists `ReviewResponse`.
11. `backend/app/services/audit_service.py`
    - `record` creates an audit record.
12. `backend/app/core/responses.py`
    - the route returns `{ "data": ... }`.

## Trace 3: `POST /api/integration-jobs/process`

1. `backend/app/api/routes/integration_ops.py`
   - `process_integration_jobs` validates `IntegrationJobsProcessRequest`.
2. `backend/app/core/auth.py`
   - `get_actor_context` resolves the active operator.
3. `backend/app/services/integration_service.py`
   - `process_jobs` checks write permissions.
4. `backend/app/jobs/integration_processor.py`
   - `process_available_jobs` claims tenant-scoped processible jobs.
5. `backend/app/repositories/integration_repository.py`
   - `list_processible_jobs` loads jobs with explicit tenant filters.
6. `backend/app/jobs/integration_processor.py`
   - updates status, attempts, and log records.
7. `backend/app/services/audit_service.py`
   - `record` stores audit entries per processed job.
8. `backend/app/repositories/integration_repository.py`
   - `commit` persists the batch.
9. `backend/app/core/responses.py`
   - the route returns `{ "data": { "processed": ..., "count": ... } }`.
