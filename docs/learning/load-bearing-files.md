# Load-Bearing Files

## `backend/app/core/auth.py`

- Load-bearing because every request depends on `get_actor_context`.
- Junior likely mistake: trusting the tenant header without re-hydrating membership.
- Mid-level notice: `ActorContext` gives services a cleaner API than raw request objects.
- Senior worry: platform access can become a subtle privilege-escalation path.

## `backend/app/core/permissions.py`

- Load-bearing because all role checks should stay reviewable and centralized.
- Junior likely mistake: duplicating checks in routes.
- Senior worry: permission drift when new endpoints skip the shared helpers.

## `backend/app/repositories/employee_repository.py`

- Load-bearing because tenant filters must remain inside the SQL query itself.
- Junior likely mistake: fetch-by-id first, tenant-check second.
- Senior worry: future eager-loading changes accidentally bypass scoped reads.

## `backend/app/services/employee_service.py`

- Load-bearing because same-tenant reference validation and sensitive writes happen here.
- Junior likely mistake: assuming foreign keys are enough to validate manager/org-unit ownership.
- Senior worry: manager cycle validation and partial-update audit gaps.

## `backend/app/services/review_service.py`

- Load-bearing because workflow correctness depends on explicit state checks.
- Junior likely mistake: setting `SUBMITTED` too early.
- Senior worry: concurrent submissions and idempotency.

## `backend/app/jobs/integration_processor.py`

- Load-bearing because it keeps job execution logic outside HTTP handlers.
- Junior likely mistake: putting the whole processor in the route.
- Senior worry: locking and idempotency once processing becomes concurrent.
