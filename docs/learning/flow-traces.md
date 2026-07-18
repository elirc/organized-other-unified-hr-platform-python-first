# Flow Traces

## Employee Update Flow

1. `backend/app/api/routes/employees.py`
   - `update_employee`
2. `backend/app/schemas/employee.py`
   - `EmployeeUpdate` validates patch data.
3. `backend/app/core/auth.py`
   - `get_actor_context`
4. `backend/app/services/employee_service.py`
   - `update_employee`
5. `backend/app/core/permissions.py`
   - `require_tenant_role`
6. `backend/app/repositories/employee_repository.py`
   - `get_by_id`
7. `backend/app/services/employee_service.py`
   - `_validate_same_tenant_refs`
8. `backend/app/services/audit_service.py`
   - `record`
9. `backend/app/repositories/employee_repository.py`
   - `commit`

## Self Review Submission Flow

1. `backend/app/api/routes/review_cycles.py`
   - `submit_self_review`
2. `backend/app/schemas/review.py`
   - `SelfReviewSubmission`
3. `backend/app/core/auth.py`
   - `get_actor_context`
4. `backend/app/core/permissions.py`
   - `require_employee_link`
5. `backend/app/repositories/review_repository.py`
   - `get_cycle`
6. `backend/app/services/review_service.py`
   - cycle status check
7. `backend/app/repositories/review_repository.py`
   - `get_assignment`
8. `backend/app/services/review_service.py`
   - actor ownership and transition checks
9. `backend/app/repositories/review_repository.py`
   - `create_response`
10. `backend/app/services/audit_service.py`
    - `record`

## Integration Retry Flow

1. `backend/app/api/routes/integration_ops.py`
   - `retry_integration_job`
2. `backend/app/core/auth.py`
   - `get_actor_context`
3. `backend/app/services/integration_service.py`
   - `retry_job`
4. `backend/app/repositories/integration_repository.py`
   - `get_job`
5. `backend/app/services/integration_service.py`
   - status transition check
6. `backend/app/services/audit_service.py`
   - `record`
7. `backend/app/repositories/integration_repository.py`
   - `commit`

## Job Processing Flow

1. `backend/app/api/routes/integration_ops.py`
   - `process_integration_jobs`
2. `backend/app/services/integration_service.py`
   - `process_jobs`
3. `backend/app/jobs/integration_processor.py`
   - `process_available_jobs`
4. `backend/app/repositories/integration_repository.py`
   - `list_processible_jobs`
5. `backend/app/jobs/integration_processor.py`
   - `_log`
6. `backend/app/services/audit_service.py`
   - `record`
7. `backend/app/repositories/integration_repository.py`
   - `commit`
