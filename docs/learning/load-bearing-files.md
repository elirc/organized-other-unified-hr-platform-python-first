# Load-Bearing Files

These are the files where a small mistake has a large blast radius. For each: why it carries load, what a junior engineer is likely to get wrong, what a senior engineer worries about, and what the code in this snapshot actually does about it. Paths are under `backend/`.

## `app/core/auth.py`

- Load-bearing because every request except `GET /api/demo/session-options` depends on `get_actor_context` (`:41-64`).
- Junior likely mistake: trusting the tenant header without re-hydrating membership. This code does not make that mistake: it loads the active membership (`:57`) and rejects non-members without a platform role (`:59-60`).
- Mid-level notice: `ActorContext` gives services a cleaner API than raw request objects; its `employee_id` and `tenant_role` properties return `None` instead of raising when there is no membership (`:32-38`), so every caller must handle `None`.
- Senior worry: platform access can become a subtle privilege-escalation path. Today the platform admin can queue and process integration jobs in any tenant without a membership (`services/integration_service.py:97-98`). The in-code note at `:62-63` names the risk. A second senior worry: the user ID is a header, so this file is the one to replace when real authentication arrives.

## `app/core/permissions.py`

- Load-bearing because all role checks should stay reviewable and centralized.
- Junior likely mistake: duplicating checks in routes. No route in this repo checks a role.
- Senior worry: permission drift when new endpoints skip the shared helpers. It has already started for platform roles: `require_platform_role` (`:15-19`) is unused, and three services each spell out their own platform rule inline (`employee_service.py:24`, `review_service.py:33`, `integration_service.py:92` and `:97`).

## `app/repositories/employee_repository.py`

- Load-bearing because tenant filters must remain inside the SQL query itself (`:19`, `:24`, `:28`).
- Junior likely mistake: fetch-by-id first, tenant-check second (for example `session.get(Employee, id)` followed by `if employee.tenant_id != ...`). That pattern loads the row and leaks its existence through timing or a different error.
- Senior worry: future eager-loading changes accidentally bypass scoped reads. `Employee.manager` and `Employee.org_unit` are relationships (`models/employee.py:49-50`); loading them follows the foreign key without a tenant filter. Today that is safe only because `_validate_same_tenant_refs` keeps references inside the tenant on the API write paths.

## `app/services/employee_service.py`

- Load-bearing because same-tenant reference validation and sensitive writes happen here.
- Junior likely mistake: assuming foreign keys are enough to validate manager/org-unit ownership. `_validate_same_tenant_refs` (`:83-104`) uses tenant-scoped lookups for exactly this reason.
- Senior worry: manager cycle validation and partial-update audit gaps. Both are real in this snapshot: only self-management is rejected (`:95-96`; note at `:103-104`), and the update audit stores changed field *names* only (`:78`). Add a third: managers can list every employee's compensation (`:24-26` admits `MANAGER`, and `EmployeeRead` includes compensation).

## `app/services/review_service.py`

- Load-bearing because workflow correctness depends on explicit state checks.
- Junior likely mistake: setting `SUBMITTED` too early. Here the status is set at `:69`, after every check (`:42-59`) and immediately before the insert and flush — if the flush fails, the session is never committed and the change is discarded.
- Senior worry: concurrent submissions and idempotency. The unique index on `(tenant_id, review_assignment_id)` (`models/review.py:63`) already stops two responses from being stored. The remaining gap is that the loser of such a race gets an unhandled `IntegrityError` (500) instead of a 409, and the note about it (`:87-88`) sits after the `return`.

## `app/jobs/integration_processor.py`

- Load-bearing because it keeps job execution logic outside HTTP handlers. It imports nothing from FastAPI.
- Junior likely mistake: putting the whole processor in the route.
- Senior worry: locking and idempotency once processing becomes concurrent. Already observable with one process: two overlapping HTTP calls select the same jobs (`repositories/integration_repository.py:46-56` takes no lock), and `RETRY_REQUIRED` jobs are re-run on every call with no attempt limit. The note at `:70-71` names the first problem.

## Two more candidates

- `app/db/session.py` — one session per request (`:20-27`) and `expire_on_commit=False` (`:17`), which is why services can return ORM objects after `commit()` and the routes can still serialize them.
- `app/seed.py` — `reset_database` (`:69-74`) drops every table. `scripts/seed_demo.py` calls it unconditionally, so pointing `APP_DATABASE_URL` at the wrong database and running the seed destroys that database's tables.

## Exercise

**Goal:** pick one file above and write the test that would fail first if its "senior worry" came true (for example: two `process` calls on the same job; a manager reading a non-report's compensation).

**Check:** the test fails against the current code for the issues this page marks as present (compensation, retry loop), and you can state in one sentence what change makes it pass.
