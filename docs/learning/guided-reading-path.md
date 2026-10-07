# Guided Reading Path

Read the backend in this order if the goal is leveling up from junior/mid toward stronger backend product engineering. Each step has a goal and a check: if you can answer the check without looking, move on. Paths are under `backend/`; line numbers refer to this snapshot.

1. Start with `app/main.py` and `app/api/router.py`.
   - Goal: understand where requests enter and how routing is composed.
   - Look for: `create_app` registers one router and two exception handlers (`main.py:16-30`); `router.py:12-16` mounts four feature routers under `/api`.
   - **Check:** name the two exception types the app turns into the `{"error": ...}` envelope, and say what happens to any other exception (it is not handled, so the client gets a plain 500).

2. Read `app/core/auth.py`, `app/core/permissions.py`, and `app/core/enums.py`.
   - Goal: understand session resolution, role separation, and employee-linked access.
   - Look for: the three failure exits in `get_actor_context` (`auth.py:50-60`), the `ActorContext` properties (`:28-38`), and the three guard helpers (`permissions.py:15-34`).
   - **Check:** explain why the Beta HR admin sending the Alpha tenant ID gets 403 and not 401, and why the platform admin sending the Alpha tenant ID gets through even though they have no Alpha membership.

3. Read one thin route module, then the matching schema, service, and repository.
   - Employees:
     - `app/api/routes/employees.py`
     - `app/schemas/employee.py`
     - `app/services/employee_service.py`
     - `app/repositories/employee_repository.py`
   - Look for: the route never touches the ORM; the service does the permission check first; `create_employee` flushes before auditing so the new ID exists (`employee_service.py:47-48`).
   - **Check:** list which roles can read one employee's record and which can change it (`employee_service.py:28-40`, `:43`, `:60`). Then say what a manager sees in the `compensation_amount` field of a colleague who does not report to them (the real number — see the auth doc).

4. Read the review workflow path.
   - `app/api/routes/review_cycles.py`
   - `app/services/review_service.py`
   - `app/repositories/review_repository.py`
   - `app/models/review.py`
   - Look for: the order of the checks in `submit_self_review` (`review_service.py:42-59`) and the unique index on `ReviewResponse` (`models/review.py:63`).
   - **Check:** if Eli submits the same self review twice, which line rejects the second attempt, and with which status code? (`:56-57`, 409, because the assignment is already `SUBMITTED`.)

5. Read the integration path.
   - `app/api/routes/integration_ops.py`
   - `app/services/integration_service.py`
   - `app/jobs/integration_processor.py`
   - `app/repositories/integration_repository.py`
   - Look for: what `process` selects (`integration_repository.py:46-56`), where `force_fail` is read (`integration_processor.py:32`), and where the single commit is (`:57`).
   - **Check:** explain why a job that keeps failing never needs the retry endpoint, and what two concurrent `process` calls could do to `attempts`.

6. Read `app/seed.py`.
   - Goal: see the realistic demo dataset and how seeded identities support testing and the UI.
   - Look for: `reset_database` (`:69-74`) drops and recreates every table; `seed_demo_data` (`:77-301`) creates two tenants, six users, five employees, five memberships, one review cycle in `SELF_REVIEW`, two assignments, and two integration jobs (one with `force_fail`).
   - **Check:** say which seeded user has no tenant membership (the platform admin), and which user is the only one who can successfully submit a self review (Eli — the only `SELF` assignment is about his employee record).

7. Finish with `tests/test_api.py`.
   - Goal: understand which boundaries are important enough to prove with route-level tests.
   - Look for: `conftest.py` builds a fresh in-memory SQLite database per test and overrides `get_db_session` with one shared session (`conftest.py:20-59`).
   - **Check:** name one rule from steps 3-5 that no test covers. (There are several: the happy-path self review, duplicate submission, the manager-cycle check, `update_employee` entirely, and anything a platform user does.)

## After the backend

The frontend (`frontend/src/`) is deliberately thin: `lib/api.ts` is the only place that calls `fetch`, and each `hooks/use-*.ts` wraps one resource with React Query. Read `lib/api.ts:35-52` to see how the demo headers are attached. Then check `backend/app/main.py` for CORS middleware (there is none) and `frontend/next.config.mjs` for a proxy (there is none) — and work out what that means for a browser on `localhost:3000` calling `localhost:8000`.
