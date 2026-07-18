# Build Journal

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
