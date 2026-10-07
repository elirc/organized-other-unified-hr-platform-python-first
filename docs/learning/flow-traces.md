# Flow Traces

Four write flows, step by step. Line numbers refer to this snapshot; paths are under `backend/`. [request-lifecycle.md](../architecture/request-lifecycle.md) covers the read path and the error path.

## Employee Update Flow

1. `app/api/routes/employees.py`
   - `update_employee` (`:60-69`)
2. `app/schemas/employee.py`
   - `EmployeeUpdate` validates patch data (`:31-42`). Every field is optional, which is what makes it a patch.
3. `app/core/auth.py`
   - `get_actor_context` (`:41-64`)
4. `app/services/employee_service.py`
   - `update_employee` (`:59-81`)
5. `app/core/permissions.py`
   - `require_tenant_role` (`:22-26`) with `{TENANT_ADMIN, HR_ADMIN}` — called at `employee_service.py:60`, *before* the employee is loaded, so a manager gets 403 whether or not the ID exists.
6. `app/repositories/employee_repository.py`
   - `get_by_id` (`:22-25`) — 404 if the ID is not in this tenant (`employee_service.py:61-63`)
7. `app/services/employee_service.py`
   - `model_dump(exclude_unset=True)` keeps only the fields the client sent (`:65`); the effective manager and org unit are "new value if sent, else current" (`:66-67`)
   - `_validate_same_tenant_refs` (`:83-104`, called at `:68`) — manager and org unit must be in this tenant; an employee cannot manage themselves
   - `setattr` for each sent field (`:70-71`)
8. `app/services/audit_service.py`
   - `record` (`:18-36`) with `EMPLOYEE_UPDATED` and the sorted list of changed field names (`employee_service.py:73-79`)
9. `app/repositories/employee_repository.py`
   - `commit` (`:38-39`, called at `employee_service.py:80`)

What can go wrong here: sending `"manager_id": null` clears the manager (fine); sending `"first_name": null` passes validation and fails at commit on a NOT NULL column (an unhandled 500). The audit row records *which* fields changed but not the old values, so a compensation change cannot be reconstructed from the audit log.

## Self Review Submission Flow

1. `app/api/routes/review_cycles.py`
   - `submit_self_review` (`:38-47`)
2. `app/schemas/review.py`
   - `SelfReviewSubmission` (`:26-28`)
3. `app/core/auth.py`
   - `get_actor_context`
4. `app/core/permissions.py`
   - `require_employee_link` (`:29-34`, called at `review_service.py:42`)
5. `app/repositories/review_repository.py`
   - `get_cycle` (`:22-24`)
6. `app/services/review_service.py`
   - cycle status check (`:46-47`) — 409 unless `SELF_REVIEW`
7. `app/repositories/review_repository.py`
   - `get_assignment` (`:26-32`)
8. `app/services/review_service.py`
   - actor ownership and transition checks (`:52-59`): `SELF` type (400), subject is the caller (403), status `PENDING`/`IN_PROGRESS` (409), no existing response (409)
9. `app/repositories/review_repository.py`
   - `create_response` (`:41-43`, called at `review_service.py:70`), then `flush`
10. `app/services/audit_service.py`
    - `record` with `SELF_REVIEW_SUBMITTED` (`review_service.py:72-78`), then commit (`:79`)

## Integration Retry Flow

1. `app/api/routes/integration_ops.py`
   - `retry_integration_job` (`:67-75`)
2. `app/core/auth.py`
   - `get_actor_context`
3. `app/services/integration_service.py`
   - `retry_job` (`:67-85`), starting with `_require_integration_write` (`:96-99`)
4. `app/repositories/integration_repository.py`
   - `get_job` (`:34-36`) — 404 if not in this tenant
5. `app/services/integration_service.py`
   - status transition check (`:72-73`): only `FAILED` or `RETRY_REQUIRED`, else 409; then `QUEUED` and the error message cleared (`:75-76`)
6. `app/services/audit_service.py`
   - `record` with `INTEGRATION_JOB_RETRIED` and `previous_attempts` (`integration_service.py:77-83`)
7. `app/repositories/integration_repository.py`
   - `commit` (`integration_service.py:84`)

Retry writes no `IntegrationLog` entry, only an audit row, so the job's own log history (returned as `logs` by `GET /api/integration-jobs`, `integration_service.py:34-39`) has a gap between "failed" and the next "started".

## Job Processing Flow

1. `app/api/routes/integration_ops.py`
   - `process_integration_jobs` (`:78-86`)
2. `app/services/integration_service.py`
   - `process_jobs` (`:87-89`)
3. `app/jobs/integration_processor.py`
   - `process_available_jobs` (`:22-58`)
4. `app/repositories/integration_repository.py`
   - `list_processible_jobs` (`:46-56`)
5. `app/jobs/integration_processor.py`
   - `_log` (`:60-68`) — "started", then either "failed and requires retry" (ERROR) or "completed successfully" (INFO)
6. `app/services/audit_service.py`
   - `record` with `INTEGRATION_JOB_PROCESSED` per job (`integration_processor.py:48-54`)
7. `app/repositories/integration_repository.py`
   - `commit` once for the batch (`integration_processor.py:57`)

## Exercises

Each has a **Goal** and a **Check** you can observe.

1. **Follow a patch end to end.**
   *Goal:* as Harper (Alpha HR admin), `PATCH /api/employees/…0403` with `{"title": "Senior Software Engineer"}`.
   *Check:* the response shows the new title, and the `audit_logs` table has a new `EMPLOYEE_UPDATED` row whose `details` is `{"changed_fields": ["title"]}`.
2. **Hit each self-review guard once.**
   *Goal:* produce a 403 (`require_employee_link` — use the platform admin), a 404 (unknown assignment ID), and a 400 (the manager assignment `…0503` as Eli).
   *Check:* three different status codes, each with the message from the line you predicted.
3. **Record old values.**
   *Goal:* change the employee update audit to store `{"field": [old, new]}` for each changed field, and leave compensation values out of it (store only that compensation changed).
   *Check:* after patching Eli's title, the audit `details` contains the old and new title; after patching `compensation_amount`, it contains the field name but no amounts.
