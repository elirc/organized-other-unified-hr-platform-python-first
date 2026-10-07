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

## The same traces with line numbers

Line numbers refer to this snapshot; paths are under `backend/app/`.

### Trace 1: `GET /api/employees`

| Step | Location | What happens |
|---|---|---|
| 1 | `main.py:20` | `app.include_router(api_router)` |
| 2 | `api/router.py:12`, `:14` | `/api` prefix; employees router added |
| 3 | `api/routes/employees.py:20`, `:28-35` | `/employees` prefix; `list_employees` handler |
| 4 | `core/auth.py:41-64` | headers → `ActorContext` (two primary-key lookups plus one membership query) |
| 5 | `api/routes/employees.py:23-25` | `build_employee_service` wires `EmployeeRepository` and `AuditService` to the same session |
| 6 | `services/employee_service.py:23-26` | platform admin/support skip the tenant check; everyone else needs tenant admin, HR admin or manager |
| 7 | `repositories/employee_repository.py:18-20` | `SELECT ... WHERE tenant_id = :t ORDER BY last_name, first_name` |
| 8 | `api/routes/employees.py:35` | `EmployeeRead.model_validate(...).model_dump()` per row |
| 9 | `core/responses.py:13-16` | `{"data": [...]}` |

Note that `get_db_session` is requested twice for this handler (once by `get_actor_context`, once by the route). FastAPI caches a dependency per request by default, so both receive the same session.

### Trace 2: `POST /api/review-cycles/{cycle_id}/submit-self-review`

| Step | Location | What happens |
|---|---|---|
| 1 | `api/routes/review_cycles.py:38-47` | path param + body |
| 2 | `schemas/review.py:26-28` | `assignment_id` required; `responses` is a non-empty dict of strings, numbers, booleans or string lists |
| 3 | `core/auth.py:41-64` | actor, tenant, membership |
| 4 | `services/review_service.py:42` | `require_employee_link` → 403 if the membership has no employee |
| 5 | `review_service.py:43-45` → `repositories/review_repository.py:22-24` | tenant-scoped cycle, 404 if missing |
| 6 | `review_service.py:46-47` | 409 unless the cycle is `SELF_REVIEW` |
| 7 | `review_service.py:49-51` → `review_repository.py:26-32` | assignment scoped by tenant **and** cycle, 404 if missing |
| 8 | `review_service.py:52-57` | 400 if not a `SELF` assignment, 403 if it is not about the caller, 409 if not `PENDING`/`IN_PROGRESS` |
| 9 | `review_service.py:58-59` → `review_repository.py:34-39` | 409 if a response already exists |
| 10 | `review_service.py:61-71` | build `ReviewResponse`, set assignment `SUBMITTED`, add, flush |
| 11 | `review_service.py:72-78` → `services/audit_service.py:18-36` | audit row in the same session |
| 12 | `review_service.py:79-85` | commit, return a plain dict that the route validates as `ReviewSubmissionResult` |

The comment at `review_service.py:87-88` sits *after* the `return`, so it is never executed — it is documentation only. It says a double submit can race; in fact the unique index on `ReviewResponse` (`models/review.py:63`) means the second insert fails at the database. What is missing is an error mapping: that failure would surface as an unhandled `IntegrityError` (a 500), not the 409 the check at step 9 returns.

### Trace 3: `POST /api/integration-jobs/process`

| Step | Location | What happens |
|---|---|---|
| 1 | `api/routes/integration_ops.py:78-86` | body validated as `IntegrationJobsProcessRequest` |
| 2 | `schemas/integration.py:64-65` | `limit` between 1 and 50, default 10 |
| 3 | `core/auth.py:41-64` | actor |
| 4 | `services/integration_service.py:87-89` | `_require_integration_write`, then delegate |
| 5 | `jobs/integration_processor.py:24` → `repositories/integration_repository.py:46-56` | oldest first, `QUEUED` or `RETRY_REQUIRED`, this tenant, `LIMIT :limit` |
| 6 | `integration_processor.py:27-30` | `PROCESSING`, `attempts += 1`, `last_run_at`, "started" log |
| 7 | `integration_processor.py:32-46` | `force_fail` in the payload → `RETRY_REQUIRED` + error log; otherwise `SUCCEEDED` + info log |
| 8 | `integration_processor.py:48-54` | one audit row per job |
| 9 | `integration_processor.py:57` | **one** commit for the whole batch |
| 10 | `integration_processor.py:58`, `api/routes/integration_ops.py:86` | `{"data": {"processed": [...], "count": n}}` |

Because step 9 commits once, a crash halfway through the batch loses the status changes, logs and audit rows of the jobs already "processed". Because a `force_fail` job lands in `RETRY_REQUIRED` and step 5 selects `RETRY_REQUIRED`, every later `process` call runs it again and increments `attempts` without limit.

## Trace 4: how errors leave the app

| Failure | Raised at | Becomes |
|---|---|---|
| Missing header, bad JSON, schema violation | FastAPI request validation | 422 `{"error": {"message": "Validation failed", "details": [...]}}` via `main.py:26-28` |
| Anticipated business failure | `AppError(...)` in `core/auth.py`, `core/permissions.py` or a service | its `status_code` and message via `main.py:22-24` |
| Database constraint (`IntegrityError`) | `flush()`/`commit()` | not handled: plain 500 without the envelope |
| Any other exception | anywhere | not handled: plain 500 |

`AppError` defaults to status 400 (`core/exceptions.py:14`), so a service that forgets `status_code=` produces a 400.

## Exercises

Each has a **Goal** and a **Check** you can observe.

1. **Trace a 404 that is really a cross-tenant request.**
   *Goal:* with the API running, call `GET /api/employees/00000000-0000-0000-0000-000000000403` as the Beta HR admin, then as the Alpha HR admin.
   *Check:* Beta gets 404 `"Employee not found"`, Alpha gets 200. Name the exact line that makes the difference (`employee_repository.py:24`).
2. **Submit Eli's self review, twice.**
   *Goal:* as Eli, `POST /api/review-cycles/…0501/submit-self-review` with `{"assignment_id": "…0502", "responses": {"summary": "ok"}}`, then repeat it.
   *Check:* the first returns 200 with `assignment_status: "SUBMITTED"`; the second returns 409 — and its message is "Invalid review assignment status transition" (step 8), not "A response already exists" (step 9), because the status check comes first.
3. **Watch the retry loop.**
   *Goal:* as Isa, call `POST /api/integration-jobs/process` three times, then `GET /api/integration-jobs`.
   *Check:* the seeded `force_fail` job (`…0604`) is in `RETRY_REQUIRED` with `attempts` increased by three, and has three new "Job failed and requires retry" logs.
4. **Cap the attempts.**
   *Goal:* add a maximum attempt count (for example 5) after which the processor sets `FAILED` instead of `RETRY_REQUIRED`.
   *Check:* after enough `process` calls the job shows `FAILED`, further `process` calls leave it alone, and `POST /api/integration-jobs/…0604/retry` moves it back to `QUEUED`.
