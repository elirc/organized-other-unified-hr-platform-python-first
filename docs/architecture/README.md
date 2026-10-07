# Architecture Overview

This repo is a Python-first recreation of a unified HR platform with three product areas living inside one multi-tenant backend: HRIS core, performance workflows, and integration operations. The main learning goal is to show how a backend-oriented product team can keep validation, permissions, tenant scoping, business rules, and job processing explicit instead of letting them spread across route handlers or UI code.

The app is a modular monolith. `backend/app/main.py` creates one FastAPI app (`create_app`, lines 16-30), `backend/app/api/router.py` composes four feature routers under `/api` (lines 12-16), and the backend keeps a deliberate split between API routes, auth/permissions, services, repositories, jobs, and ORM models.

```
HTTP request
  -> api/routes/<feature>.py      thin handler; Pydantic body; Depends(get_actor_context)
  -> core/auth.py                  headers -> User, Tenant, TenantMembership -> ActorContext
  -> services/<feature>_service.py permission guard (core/permissions.py), business rules
  -> repositories/<feature>_repository.py   every query filtered by tenant_id
  -> services/audit_service.py     AuditLog row added in the same session
  -> repository.commit()           one commit per request
  -> core/responses.py             {"data": ...}
errors: AppError -> main.py:22-24 envelope; RequestValidationError -> main.py:26-28 (422)
```

## Product Summary

- HRIS core: employee records, org structure, manager relationships, employment status, compensation, and tenant-scoped lifecycle data. Exposed through list/get/create/patch on `/api/employees`; org units have no API of their own.
- Performance platform: review cycles, goals, self reviews, review assignments, feedback requests, and calibration sessions. Only listing cycles and submitting a self review have routes; goals, feedback requests and calibration sessions exist as models and seed rows, but no route, service or repository reads them.
- Integration hub: integration configs, mapping rules, queue/retry/process flows, logs, and support-friendly debugging behavior. Mapping rules are seeded but unused, and "processing" is simulated: a job fails only if its payload contains `"force_fail": true` (`backend/app/jobs/integration_processor.py:32`), otherwise it succeeds.

## Why Multi-Tenancy Is First-Class

Multi-tenancy is the main correctness constraint in this product shape. Every business entity except platform-only identity is tenant-owned, and the highest-risk bug class is accidental cross-tenant access. That is why tenant context is resolved once in `backend/app/core/auth.py`, every tenant-owned repository query includes `tenant_id`, and cross-tenant behavior is exercised by route-level tests in `backend/tests/test_api.py` — two of the seven tests: a Beta HR admin gets a 404 for an Alpha employee (`test_api.py:57-65`) and sees only Beta's one employee in the list (`:68-78`). Those tests run on SQLite, so they prove the query filters, not PostgreSQL-specific behaviour.

## Chosen Stack

- Backend: Python 3.12+, FastAPI, SQLAlchemy 2.x, Alembic, PostgreSQL, Pydantic v2, pytest, httpx (minimum versions in `backend/pyproject.toml`)
- Frontend: Next.js 15 app router, React 19, TypeScript, Tailwind 3, TanStack React Query 5 (`frontend/package.json`)
- Infra: Docker Compose for local Postgres, demo seed script in `backend/scripts/seed_demo.py`

## Main Decisions

### 1. Modular monolith over microservices

Why it matters: the goal is learning backend product engineering, not spending the learning budget on distributed systems.

Options considered:

- Modular monolith with explicit layers
- Separate services per domain
- API app plus immediately separate worker service

Choice: modular monolith with a worker seam.

Why: the repo keeps auth, RBAC, tenant rules, and audit behavior centralized and reviewable while still isolating the background-processing boundary in `backend/app/jobs/integration_processor.py`.

### 2. Explicit request-resolved tenant context

Why it matters: hidden tenant derivation is a common source of data leaks.

Options considered:

- Resolve actor and tenant once per request from headers
- Infer tenant inside repositories
- Infer tenant from URL shape only

Choice: resolve once in `backend/app/core/auth.py` with `ActorContext`.

Why: services receive a typed actor/tenant object, which keeps permission and scoping decisions easy to audit.

### 3. Service and repository layers over direct ORM in routes

Why it matters: this product has state transitions and tenant-sensitive references, not just CRUD.

Options considered:

- Routes directly using ORM
- Services only
- Services plus repositories

Choice: services plus repositories.

Why: routes stay thin, services own business rules, and repositories own query shape and tenant filters.

### 4. Synchronous worker seam before real async infrastructure

Why it matters: the product needs jobs, retries, and logs now, but not the full operational cost of Celery or distributed workers yet.

Options considered:

- Add Celery/RQ immediately
- Process jobs in route handlers
- Keep processing callable from a route but isolate it in worker-style code

Choice: isolate processing in `backend/app/jobs/integration_processor.py` and call it from `IntegrationService.process_jobs`.

Why: this preserves a realistic upgrade path without burying execution logic inside HTTP code.

## What these decisions cost in this snapshot

Each decision above is visible in the code, and so is its price. All of the following were checked by reading the code; none was run.

### Modular monolith: one session, one commit

`backend/app/db/session.py:20-27` gives each request one SQLAlchemy session, and every write path ends with exactly one `commit()`. For example, `EmployeeService.create_employee` adds the employee, flushes to get its ID, records the audit row, then commits (`backend/app/services/employee_service.py:46-56`). The business write and its audit row succeed or fail together. That is the main payoff of the monolith, and a future split into services would have to rebuild it (for example with an outbox).

### Header-resolved actor context: the right shape, but no authentication

`get_actor_context` (`backend/app/core/auth.py:41-64`) re-reads the user, tenant and membership from the database, so a forged tenant ID on its own gets you nothing: without an active membership a normal user is rejected with 403 (`:59-60`). But the user ID is also just a header, so anyone who knows a user's ID *is* that user. That is acceptable for a demo; the identity source has to change before real data goes in. See [auth-and-permissions.md](auth-and-permissions.md).

### Services plus repositories: consistent, with unmapped database errors

The layering is applied uniformly: no route touches the ORM directly, and every repository method that reads tenant-owned rows filters by `tenant_id`. The gap is at the edge. Services raise `AppError` for the failures they anticipate, but database failures they do not anticipate have no handler in `main.py` and reach the client as a plain 500 without the error envelope. Two examples:

- a duplicate employee email or `external_id` within a tenant, which hits the unique indexes in `backend/app/models/employee.py:30-33` at the `flush()` in `employee_service.py:48`;
- a `PATCH` that sends `"first_name": null`. `EmployeeUpdate` types every field as optional (`backend/app/schemas/employee.py:31-42`), `model_dump(exclude_unset=True)` keeps the explicit `null` (`employee_service.py:65`), and the column is NOT NULL.

### Synchronous worker seam: no claim step

`IntegrationProcessor.process_available_jobs` (`backend/app/jobs/integration_processor.py:22-58`) selects up to `limit` jobs in `QUEUED` or `RETRY_REQUIRED`, sets each one to `PROCESSING` and then straight to its final status, and commits once at the end. `PROCESSING` is never visible to another request, and the select takes no lock. Two overlapping `POST /api/integration-jobs/process` calls can pick the same job and both increment `attempts`. The note at lines 70-71 of the processor says the same. A real worker needs a claim step first (`SELECT ... FOR UPDATE SKIP LOCKED`, or an atomic `UPDATE ... RETURNING`).

Because `RETRY_REQUIRED` jobs are picked up by `process` directly (`backend/app/repositories/integration_repository.py:51`), the separate retry endpoint is not needed to re-run a failed job; it only moves the job back to `QUEUED`. The status `FAILED` is accepted by `retry_job` but nothing ever sets it.

## Exercises

Each exercise has a **Goal** and a **Check** you can observe.

1. **Map the layers yourself.**
   *Goal:* pick `PATCH /api/employees/{id}` and name the file and function for each arrow in the diagram at the top.
   *Check:* your list matches the "Employee Update Flow" in [../learning/flow-traces.md](../learning/flow-traces.md), including the detail that the role check (`require_tenant_role`) runs *before* the employee is loaded (`employee_service.py:60-61`).
2. **Prove the commit boundary.**
   *Goal:* against the running API (not the test client), temporarily add `raise RuntimeError("audit down")` as the first line of `AuditService.record`, restart uvicorn, and `POST /api/employees` as Harper (Alpha HR admin) with a valid new employee. Then revert the change.
   *Check:* the POST returns 500, and a following `GET /api/employees` as Harper still returns four Alpha employees: the flushed row was rolled back when the request's session closed. (Do not try this through `backend/tests/conftest.py`: its override yields the *same* session to every request (`conftest.py:50-53`), so the flushed-but-uncommitted row would still be visible to the next request in the test.)
3. **Turn integrity errors into envelopes.**
   *Goal:* register an exception handler for `sqlalchemy.exc.IntegrityError` in `create_app` that returns `error_response("Conflict", status_code=409)`.
   *Check:* posting an employee with `external_id: "ALPHA-EMP-001"` (already seeded) as Harper returns 409 with `{"error": {"message": "Conflict", ...}}` instead of a 500.
4. **Design the claim step.**
   *Goal:* write the SQLAlchemy statement that atomically moves up to `limit` `QUEUED`/`RETRY_REQUIRED` jobs for one tenant to `PROCESSING` and returns them.
   *Check:* explain in two sentences why two concurrent `process` calls can no longer both increment `attempts` on the same job — and note that SQLite, which the tests use, does not support `SKIP LOCKED`, so this needs a PostgreSQL test.
