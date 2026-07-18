"""Centralized permission guards for platform and tenant-scoped actions.

This file is called by services before sensitive reads or writes.
It calls the resolved ActorContext and role enums; it should stay small and reviewable.
A junior engineer often scatters ad hoc `if role == ...` checks across route handlers and repositories.
"""

from collections.abc import Iterable

from app.core.auth import ActorContext
from app.core.enums import PlatformRole, TenantRole
from app.core.exceptions import AppError


def require_platform_role(actor: ActorContext, allowed_roles: Iterable[PlatformRole]) -> None:
    """Require one of the given platform roles."""

    if actor.platform_role not in set(allowed_roles):
        raise AppError("Platform permission denied", status_code=403)


def require_tenant_role(actor: ActorContext, allowed_roles: Iterable[TenantRole]) -> None:
    """Require one of the given tenant roles for tenant-scoped operations."""

    if actor.membership is None or actor.tenant_role not in set(allowed_roles):
        raise AppError("Tenant permission denied", status_code=403)


def require_employee_link(actor: ActorContext) -> str:
    """Require the actor to be linked to an employee record in the active tenant."""

    if actor.employee_id is None:
        raise AppError("This action requires an employee-linked membership", status_code=403)
    return actor.employee_id
