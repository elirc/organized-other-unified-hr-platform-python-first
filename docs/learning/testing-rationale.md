# Testing Rationale

The tests intentionally focus on boundary failures more than on raw CRUD success cases. There are seven tests, all in `backend/tests/test_api.py`, all async route-level tests marked `@pytest.mark.anyio`.

## Why These Test Categories

### Auth and permission enforcement

- `backend/tests/test_api.py::test_employee_role_cannot_create_employee` (`:21-36`) — Eli (`EMPLOYEE`) posts a valid employee and gets 403 `"Tenant permission denied"` from `require_tenant_role`.

Why: a corporate CRUD app fails badly when unauthorized writes are easy.

### Validation boundary rejection

- `backend/tests/test_api.py::test_employee_create_rejects_invalid_email_at_validation_boundary` (`:39-54`) — Harper (`HR_ADMIN`) posts `"email": "not-an-email"` and gets 422 `"Validation failed"` from the handler in `app/main.py:26-28`.

Why: malformed payloads should fail in the schema layer before business logic runs. Because Harper is allowed to create employees, the 422 cannot be a permission failure in disguise — a good detail to copy.

### Invalid state/status transitions

- `backend/tests/test_api.py::test_self_review_submission_rejects_invalid_cycle_state` (`:81-98`) — the test closes the seeded cycle directly in the database, then Eli's submission gets 409 with "current cycle state" in the message.
- `backend/tests/test_api.py::test_integration_retry_rejects_invalid_transition` (`:101-114`) — the test sets the queued job to `"SUCCEEDED"` directly, then Isa's retry gets 409.

Why: workflow correctness is a core product requirement here, not a nice-to-have.

### Tenant isolation and cross-tenant rejection

- `backend/tests/test_api.py::test_cross_tenant_employee_detail_is_not_visible` (`:57-65`) — Beta HR admin asks for Eli's employee record and gets 404 `"Employee not found"`, the same answer as for a nonexistent ID.
- `backend/tests/test_api.py::test_employee_list_is_tenant_scoped` (`:68-78`) — Beta HR admin's list has exactly one employee, from Beta.

Why: this is the highest-risk bug class in a multi-tenant product.

### Worker-style processing seam

- `backend/tests/test_api.py::test_integration_job_process_updates_status_and_logs` (`:117-129`) — Isa processes with `limit: 5`; the test asserts 200 and that both seeded job IDs appear in `processed`.

Why: the app needs to prove that job processing is real behavior, not just an empty placeholder. Note the gap between the test's name and its assertions: it does not check any resulting status, `attempts`, or log row. A processor that marked every job `SUCCEEDED` (ignoring `force_fail`), or wrote no logs, would still pass.

## Why Route-Level Tests

Route-level tests verify more of the real system at once:

- dependency injection
- header-based session resolution
- Pydantic validation
- service-layer permission checks
- repository scoping
- response envelope shape

That is why `backend/tests/conftest.py` uses `httpx.AsyncClient` with `ASGITransport` against the actual FastAPI app (`:46-59`) instead of testing only pure service functions.

## How the test database works — and what it cannot prove

`conftest.py` creates a new in-memory SQLite engine per test with `StaticPool` (so every connection sees the same memory database) and builds the schema with `Base.metadata.create_all` (`:20-32`). It then seeds the same demo data the app uses (`:35-43`) and overrides `get_db_session` to yield that one session to every request in the test (`:50-53`).

Consequences worth knowing:

- **The tests never run the Alembic migration.** Drift between `app/models/` and `alembic/versions/c48749a6f9bb_initial_schema.py` would go unnoticed.
- **SQLite is not PostgreSQL.** SQLite does not enforce foreign keys unless `PRAGMA foreign_keys=ON` is set, and this setup does not set it, so a test cannot catch an insert that references a missing row. Locking (`SELECT ... FOR UPDATE`) and concurrency behaviour cannot be tested here either.
- **All requests in a test share one session.** Anything a request flushes but does not commit is still visible to the next request in the same test, so "was it rolled back?" questions cannot be answered with this fixture.
- **Async marker without a backend pin.** The tests rely on AnyIO's pytest plugin (`@pytest.mark.anyio`). AnyIO comes in through `httpx`; `pyproject.toml` lists neither `anyio` nor an `anyio_backend` fixture, so the backend used is the plugin's default.

## Blind spots

Behaviour with no test at all, each one a real rule in the code:

| Rule | Where | Suggested test |
|---|---|---|
| Successful self review | `review_service.py:61-85` | Eli submits; 200, `assignment_status == "SUBMITTED"`, one `ReviewResponse` row |
| Duplicate self review | `review_service.py:56-59` | submit twice; second is 409 |
| Employee update, all of it | `employee_service.py:59-81` | HR admin patch succeeds; manager patch is 403; self-manager is 400; other tenant's manager is 400 |
| Employee can read only self | `employee_service.py:37-40` | Eli reads Maya; 403 |
| Platform roles | `employee_service.py:24`, `integration_service.py:92-98` | platform admin lists Alpha employees (200) and creates one (403) |
| Processing outcomes | `integration_processor.py:32-46` | after `process`: queued job `SUCCEEDED`, `force_fail` job `RETRY_REQUIRED`, two *new* log rows each (the `force_fail` job also has one seeded log), `attempts` +1 |
| Cross-tenant config on job create | `integration_service.py:43-45` | Beta HR admin queues a job with Alpha's config ID; 404 |
| Duplicate email | unique index `models/employee.py:31` | create twice; today this is an unhandled 500 — the test documents the bug |

## Exercises

Each has a **Goal** and a **Check** you can observe.

1. **Strengthen the processing test.**
   *Goal:* after the `process` call, load both jobs from `db_session` and assert their statuses, `attempts`, and the number of `IntegrationLog` rows per job.
   *Check:* the test passes on the current code, and it fails if you temporarily change `integration_processor.py:32` to `should_fail = False`.
2. **Close the duplicate-submission gap.**
   *Goal:* write the "submit twice" test from the table.
   *Check:* it passes, and the second response's message is `"Invalid review assignment status transition"` — then reorder the checks in `submit_self_review` so the duplicate-response check runs first and update the expected message.
3. **Turn on foreign keys in tests.**
   *Goal:* add an SQLAlchemy `connect` event listener in `conftest.py` that runs `PRAGMA foreign_keys=ON`.
   *Check:* the existing seven tests still pass (the seed is consistent), and a new test that inserts an `Employee` with a made-up `manager_id` directly through `db_session` now raises `IntegrityError` on commit.
4. **Run one test against PostgreSQL.**
   *Goal:* add an opt-in fixture (for example behind an environment variable) that uses the Compose database and `alembic upgrade head` instead of `create_all`.
   *Check:* `test_employee_list_is_tenant_scoped` passes against PostgreSQL, which also proves the migration matches the models closely enough for the seed to load.
