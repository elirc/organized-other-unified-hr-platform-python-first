# Guided Reading Path

Read the backend in this order if the goal is leveling up from junior/mid toward stronger backend product engineering.

1. Start with `backend/app/main.py` and `backend/app/api/router.py`.
   - Goal: understand where requests enter and how routing is composed.

2. Read `backend/app/core/auth.py`, `backend/app/core/permissions.py`, and `backend/app/core/enums.py`.
   - Goal: understand session resolution, role separation, and employee-linked access.

3. Read one thin route module, then the matching schema, service, and repository.
   - Employees:
     - `backend/app/api/routes/employees.py`
     - `backend/app/schemas/employee.py`
     - `backend/app/services/employee_service.py`
     - `backend/app/repositories/employee_repository.py`

4. Read the review workflow path.
   - `backend/app/api/routes/review_cycles.py`
   - `backend/app/services/review_service.py`
   - `backend/app/repositories/review_repository.py`
   - `backend/app/models/review.py`

5. Read the integration path.
   - `backend/app/api/routes/integration_ops.py`
   - `backend/app/services/integration_service.py`
   - `backend/app/jobs/integration_processor.py`
   - `backend/app/repositories/integration_repository.py`

6. Read `backend/app/seed.py`.
   - Goal: see the realistic demo dataset and how seeded identities support testing and the UI.

7. Finish with `backend/tests/test_api.py`.
   - Goal: understand which boundaries are important enough to prove with route-level tests.
