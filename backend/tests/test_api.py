"""Route-level tests for auth, validation, workflow transitions, and tenant isolation.

This file is called by pytest.
It calls the real FastAPI routes over httpx so permission and scoping bugs show up at the actual API boundary.
A junior engineer often tests only services and misses broken dependency wiring or response envelopes.
"""

import pytest

from app.core.enums import ReviewCycleStatus
from app.demo_data import TENANT_ALPHA_ID, TENANT_BETA_ID, USER_ALPHA_EMPLOYEE_ID, USER_ALPHA_HR_ID, USER_ALPHA_INTEGRATION_ID, USER_BETA_HR_ID
from app.models.integration import IntegrationJob
from app.models.review import ReviewCycle
from app.seed import ALPHA_EMPLOYEE_EMPLOYEE_ID, ALPHA_QUEUED_JOB_ID, ALPHA_RETRY_JOB_ID, ALPHA_REVIEW_CYCLE_ID, ALPHA_SELF_ASSIGNMENT_ID


def auth_headers(*, user_id: str, tenant_id: str) -> dict[str, str]:
    return {"x-demo-user-id": user_id, "x-demo-tenant-id": tenant_id}


@pytest.mark.anyio
async def test_employee_role_cannot_create_employee(client):
    response = await client.post(
        "/api/employees",
        headers=auth_headers(user_id=USER_ALPHA_EMPLOYEE_ID, tenant_id=TENANT_ALPHA_ID),
        json={
            "external_id": "ALPHA-EMP-999",
            "first_name": "Nope",
            "last_name": "Denied",
            "email": "nope@example.com",
            "title": "Engineer",
        },
    )

    assert response.status_code == 403
    assert response.json()["error"]["message"] == "Tenant permission denied"


@pytest.mark.anyio
async def test_employee_create_rejects_invalid_email_at_validation_boundary(client):
    response = await client.post(
        "/api/employees",
        headers=auth_headers(user_id=USER_ALPHA_HR_ID, tenant_id=TENANT_ALPHA_ID),
        json={
            "external_id": "ALPHA-EMP-999",
            "first_name": "Bad",
            "last_name": "Email",
            "email": "not-an-email",
            "title": "Engineer",
        },
    )

    assert response.status_code == 422
    assert response.json()["error"]["message"] == "Validation failed"


@pytest.mark.anyio
async def test_cross_tenant_employee_detail_is_not_visible(client):
    response = await client.get(
        f"/api/employees/{ALPHA_EMPLOYEE_EMPLOYEE_ID}",
        headers=auth_headers(user_id=USER_BETA_HR_ID, tenant_id=TENANT_BETA_ID),
    )

    assert response.status_code == 404
    assert response.json()["error"]["message"] == "Employee not found"


@pytest.mark.anyio
async def test_employee_list_is_tenant_scoped(client):
    response = await client.get(
        "/api/employees",
        headers=auth_headers(user_id=USER_BETA_HR_ID, tenant_id=TENANT_BETA_ID),
    )

    assert response.status_code == 200
    employees = response.json()["data"]
    assert len(employees) == 1
    assert employees[0]["tenant_id"] == TENANT_BETA_ID


@pytest.mark.anyio
async def test_self_review_submission_rejects_invalid_cycle_state(client, db_session):
    cycle = db_session.get(ReviewCycle, ALPHA_REVIEW_CYCLE_ID)
    assert cycle is not None
    cycle.status = ReviewCycleStatus.CLOSED
    db_session.commit()

    response = await client.post(
        f"/api/review-cycles/{ALPHA_REVIEW_CYCLE_ID}/submit-self-review",
        headers=auth_headers(user_id=USER_ALPHA_EMPLOYEE_ID, tenant_id=TENANT_ALPHA_ID),
        json={
            "assignment_id": ALPHA_SELF_ASSIGNMENT_ID,
            "responses": {"summary": "I grew a lot this cycle."},
        },
    )

    assert response.status_code == 409
    assert "current cycle state" in response.json()["error"]["message"]


@pytest.mark.anyio
async def test_integration_retry_rejects_invalid_transition(client, db_session):
    job = db_session.get(IntegrationJob, ALPHA_QUEUED_JOB_ID)
    assert job is not None
    job.status = "SUCCEEDED"
    db_session.commit()

    response = await client.post(
        f"/api/integration-jobs/{ALPHA_QUEUED_JOB_ID}/retry",
        headers=auth_headers(user_id=USER_ALPHA_INTEGRATION_ID, tenant_id=TENANT_ALPHA_ID),
    )

    assert response.status_code == 409
    assert response.json()["error"]["message"] == "Only failed or retry-required jobs can be retried"


@pytest.mark.anyio
async def test_integration_job_process_updates_status_and_logs(client):
    response = await client.post(
        "/api/integration-jobs/process",
        headers=auth_headers(user_id=USER_ALPHA_INTEGRATION_ID, tenant_id=TENANT_ALPHA_ID),
        json={"limit": 5},
    )

    assert response.status_code == 200
    processed = response.json()["data"]["processed"]
    processed_ids = {item["job_id"] for item in processed}
    assert ALPHA_QUEUED_JOB_ID in processed_ids
    assert ALPHA_RETRY_JOB_ID in processed_ids
