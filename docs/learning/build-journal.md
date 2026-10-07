# Build Journal

> **Reading note (2026-10 docs pass).** The decision log and the "PR-like slices" below are the author's account of how the project was built. The repository is a single-commit snapshot, so the slice order cannot be seen in history. What can be checked is that each slice's files exist and do what the slice says; [Slice check against this snapshot](#slice-check-against-this-snapshot) at the end does that, slice by slice, with line numbers and an exercise for each.

## Product Summary

This repo rebuilds the unified HR platform as a Python-first modular monolith so the backend can be compared against a TypeScript-first version over time. The app combines tenant-scoped HRIS data, performance-review workflows, and integration operations in one codebase with explicit boundaries around auth, RBAC, tenant scoping, services, repositories, and jobs. The frontend stays intentionally thin so the strongest learning artifacts are the backend files and the route-level tests.

## Major Decision Log

### Decision: modular monolith vs split services

Why it matters: this product has cross-cutting concerns everywhere, especially auth, audit, and tenant isolation.

Options:

- Modular monolith
- Separate microservices by domain
- API app plus separate worker app from day one

Choice: modular monolith with a worker-style seam.

Why: it keeps request tracing, testability, and cross-cutting reviewability strong while still leaving a clean extraction point in `backend/app/jobs/integration_processor.py`.

What engineers notice:

- Junior: easier to follow end to end.
- Mid-level: fewer moving parts and cleaner transactions.
- Senior: centralized security-sensitive rules are easier to audit.

### Decision: explicit actor context vs hidden tenant derivation

Why it matters: tenant leaks usually happen when tenant information is inferred too late or too implicitly.

Options:

- Resolve user and tenant once into `ActorContext`
- Infer tenant inside repositories
- Infer tenant from URL conventions only

Choice: explicit `ActorContext` in `backend/app/core/auth.py`.

Why: services can receive one typed object instead of raw request state plus scattered lookup logic.

What engineers notice:

- Junior: fewer places to look for auth state.
- Mid-level: clearer service APIs.
- Senior: less room for accidental bypasses.

### Decision: service + repository layering vs direct ORM in routes

Why it matters: this app has more than CRUD. It has same-tenant reference checks, workflow states, retries, and audits.

Options:

- Direct ORM in routes
- Services only
- Services plus repositories

Choice: services plus repositories.

Why: routes stay small, business logic stays testable, and query shapes remain reviewable.

### Decision: route-triggered processing with a worker seam

Why it matters: the integration area needs jobs now, but adding a full queue stack immediately would distract from the core learning goals.

Options:

- Real queue and worker system now
- Process jobs entirely inside routes
- Route-triggered processing that delegates into worker-style code

Choice: route-triggered processing that delegates into `backend/app/jobs/integration_processor.py`.

Why: it demonstrates the right layering now and leaves a realistic path to future worker extraction.

## PR-Like Slices

### Slice 1: App shell and shared primitives

Purpose: establish the repo shape and shared backend primitives before features.

Files with novel logic:

- `backend/app/main.py`
- `backend/app/api/router.py`
- `backend/app/core/enums.py`
- `backend/app/core/exceptions.py`
- `backend/app/core/responses.py`
- `backend/app/db/base.py`
- `backend/app/db/session.py`

Reviewer focus areas:

- consistent API envelope
- shared enum coverage
- whether the repo shape matches the intended layering

Junior reviewer might miss: if shared status enums are incomplete, later service logic will silently drift into string literals.

### Slice 2: Tenancy, auth, permissions, and schema foundation

Purpose: make tenant context and authorization explicit before feature routes exist.

Files with novel logic:

- `backend/app/models/tenant.py`
- `backend/app/core/auth.py`
- `backend/app/core/permissions.py`
- `backend/app/repositories/auth_repository.py`
- `backend/app/models/employee.py`
- `backend/app/models/review.py`
- `backend/app/models/integration.py`
- `backend/app/models/audit.py`

Reviewer focus areas:

- platform vs tenant role separation
- membership-linked employee context
- whether models reflect real tenant ownership

Junior reviewer might miss: allowing platform users into tenant context is useful, but dangerous if later write paths start inheriting that access accidentally.

### Slice 3: Employee CRUD with explicit tenant-safe references

Purpose: build the first real end-to-end HRIS flow.

Files with novel logic:

- `backend/app/schemas/employee.py`
- `backend/app/repositories/employee_repository.py`
- `backend/app/services/employee_service.py`
- `backend/app/api/routes/employees.py`
- `backend/app/services/audit_service.py`

Reviewer focus areas:

- same-tenant manager and org-unit validation
- read vs write permissions
- audit coverage on sensitive changes

Junior reviewer might miss: a foreign key does not prove the referenced row belongs to the active tenant.

### Slice 4: Review workflow path

Purpose: demonstrate stateful workflow logic and employee-linked auth.

Files with novel logic:

- `backend/app/schemas/review.py`
- `backend/app/repositories/review_repository.py`
- `backend/app/services/review_service.py`
- `backend/app/api/routes/review_cycles.py`

Reviewer focus areas:

- cycle-state gating
- assignment ownership checks
- duplicate submission protection

Junior reviewer might miss: “self review” means both the cycle state and the actor-to-employee link must be valid, not just the route path.

### Slice 5: Integration ops and worker seam

Purpose: build queue/retry/process flows with explicit job state transitions.

Files with novel logic:

- `backend/app/schemas/integration.py`
- `backend/app/repositories/integration_repository.py`
- `backend/app/services/integration_service.py`
- `backend/app/jobs/integration_processor.py`
- `backend/app/api/routes/integration_ops.py`

Reviewer focus areas:

- retry transition rules
- processible-job query scoping
- route/service/processor separation

Junior reviewer might miss: worker-style logic belongs in the processor even if the first caller is still an HTTP route.

### Slice 6: Demo data, tests, migrations, and teaching docs

Purpose: make the system runnable, inspectable, and teachable.

Files with novel logic:

- `backend/app/seed.py`
- `backend/scripts/seed_demo.py`
- `backend/tests/conftest.py`
- `backend/tests/test_api.py`
- `backend/alembic/versions/c48749a6f9bb_initial_schema.py`
- `docs/architecture/*`
- `docs/learning/*`

Reviewer focus areas:

- whether seed data actually exercises the intended roles and tenant boundaries
- whether tests prove the highest-risk failures
- whether docs point to real code instead of generic patterns

## Slice check against this snapshot

Every file named in the six slices exists. Below, for each slice: what the code delivers, what the "junior reviewer might miss" warning looks like in the code today, and one exercise. Paths are under `backend/`; nothing here was run.

### Slice 1: App shell and shared primitives — delivered

- One envelope for success (`app/core/responses.py:13-16`) and for the two handled error types (`app/main.py:22-28`).
- Enums cover every status column; services compare against enum members, not string literals (for example `integration_service.py:72`). The only string literal status in the repo is in a test (`tests/test_api.py:105`, `job.status = "SUCCEEDED"`), which works because the enums are `StrEnum`.
- Missed by the slice: no handler for database errors, so the "consistent API envelope" stops at `AppError` and validation errors.
- **Exercise.** *Goal:* find every place a response is built without `success_response` or `error_response`. *Check:* there are none in `app/api/routes/`; the unhandled-exception path in FastAPI is the only exception.

### Slice 2: Tenancy, auth, permissions, schema — delivered, with a drift risk

- `ActorContext` and the three guards are in place (`app/core/auth.py:20-64`, `app/core/permissions.py:15-34`).
- The warning ("platform users in tenant context... write paths inheriting that access") has come true in one place: `_require_integration_write` lets `PLATFORM_ADMIN` queue, retry and process jobs in any tenant without a membership (`app/services/integration_service.py:96-99`).
- **Exercise.** *Goal:* list every write path and the platform role(s) it admits. *Check:* employee writes admit none; integration writes admit `PLATFORM_ADMIN`; self review admits none (it needs an employee link).

### Slice 3: Employee CRUD with tenant-safe references — delivered, minus delete

- Create, read, list and patch exist; there is no delete or terminate endpoint (`app/api/routes/employees.py`).
- Same-tenant manager and org-unit checks: `app/services/employee_service.py:83-101`.
- Audit on create (`:49-55`) and update (`:73-79`).
- The warning ("a foreign key does not prove the referenced row belongs to the active tenant") is handled for manager and org unit on the API paths. Not handled: manager cycles longer than one step, and managers reading everyone's compensation.
- **Exercise.** *Goal:* as Harper, `PATCH` Eli (`…0403`) with Beta's org unit `…0303`. *Check:* 400 `"Org unit must belong to the active tenant"`, even though the ID exists.

### Slice 4: Review workflow path — delivered for self review only

- `submit_self_review` checks cycle state, assignment type, ownership, status and duplicates in that order (`app/services/review_service.py:41-59`).
- Manager reviews, peer reviews, goals, feedback requests and calibration exist as models (`app/models/review.py`) but have no service code.
- The warning ("self review means both the cycle state and the actor-to-employee link must be valid") matches the code: `require_employee_link` at `:42`, the cycle check at `:46-47`, the subject check at `:54-55`.
- **Exercise.** *Goal:* as Maya, submit the manager assignment `…0503`. *Check:* 400 `"Only self-review assignments can be submitted here"` — the endpoint deliberately refuses manager reviews, so building them is a new slice.

### Slice 5: Integration ops and worker seam — delivered, simulated

- Queue, list, retry and process exist (`app/api/routes/integration_ops.py`). "Processing" succeeds unless the payload has `force_fail` (`app/jobs/integration_processor.py:32`); there is no upstream call.
- Retry rules: `app/services/integration_service.py:72-73`.
- The warning ("worker-style logic belongs in the processor") is respected: the processor has no FastAPI imports and could be called from a CLI.
- Missed by the slice: no claim/lock step and no attempt limit (see [request-lifecycle.md](../architecture/request-lifecycle.md), Trace 3).
- **Exercise.** *Goal:* write a 10-line script that builds a session from `SessionLocal`, constructs `IntegrationProcessor` and an `ActorContext` for Isa, and calls `process_available_jobs`. *Check:* the queued job becomes `SUCCEEDED` without the HTTP server running — proof that the seam is real.

### Slice 6: Demo data, tests, migrations, docs — delivered, with two caveats

- Seed, stable IDs, seven route tests, one migration and these docs all exist.
- Caveat 1: `scripts/seed_demo.py` drops and recreates tables from the models (`app/seed.py:69-74`), so after seeding, the schema in use comes from `create_all`, not from Alembic.
- Caveat 2: the tests run on SQLite with foreign keys off; see [testing-rationale.md](testing-rationale.md).
- The reviewer focus "whether tests prove the highest-risk failures": they cover tenant isolation and three rejection paths, but no successful workflow and nothing about platform roles.
- **Exercise.** *Goal:* list the eleven files under `docs/` and, for each, one code path it names. *Check:* every path you list exists in `backend/` or `frontend/` — the docs point at real code, as the slice intended.
