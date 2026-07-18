"""Demo support routes used by the local frontend session switcher.

This file is called by the top-level API router.
It calls the demo session metadata so the UI can switch actors without embedding backend-only knowledge.
A junior engineer often treats demo auth as a throwaway detail, but stable demo tooling speeds up backend review and testing.
"""

from fastapi import APIRouter

from app.core.responses import success_response
from app.demo_data import (
    TENANT_ALPHA_ID,
    TENANT_BETA_ID,
    USER_ALPHA_EMPLOYEE_ID,
    USER_ALPHA_HR_ID,
    USER_ALPHA_INTEGRATION_ID,
    USER_ALPHA_MANAGER_ID,
    USER_BETA_HR_ID,
    USER_PLATFORM_ADMIN_ID,
)
from app.schemas.demo import DemoSessionOption

router = APIRouter(prefix="/demo")


@router.get("/session-options")
def get_demo_session_options() -> dict:
    options = [
        DemoSessionOption(
            label="Platform Admin @ Alpha",
            user_id=USER_PLATFORM_ADMIN_ID,
            tenant_id=TENANT_ALPHA_ID,
            description="Platform admin operating inside tenant Alpha for support and admin review.",
        ),
        DemoSessionOption(
            label="Alpha HR Admin",
            user_id=USER_ALPHA_HR_ID,
            tenant_id=TENANT_ALPHA_ID,
            description="Tenant-scoped HR admin for employee and review administration.",
        ),
        DemoSessionOption(
            label="Alpha Manager",
            user_id=USER_ALPHA_MANAGER_ID,
            tenant_id=TENANT_ALPHA_ID,
            description="Manager role for tenant-scoped employee visibility.",
        ),
        DemoSessionOption(
            label="Alpha Employee",
            user_id=USER_ALPHA_EMPLOYEE_ID,
            tenant_id=TENANT_ALPHA_ID,
            description="Employee-linked membership used to submit a self review.",
        ),
        DemoSessionOption(
            label="Alpha Integration Admin",
            user_id=USER_ALPHA_INTEGRATION_ID,
            tenant_id=TENANT_ALPHA_ID,
            description="Operator focused on integration config and job workflows.",
        ),
        DemoSessionOption(
            label="Beta HR Admin",
            user_id=USER_BETA_HR_ID,
            tenant_id=TENANT_BETA_ID,
            description="Second-tenant user for proving cross-tenant isolation.",
        ),
    ]
    return success_response([option.model_dump() for option in options])
