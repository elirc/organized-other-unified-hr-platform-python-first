"""Session resolution and actor context for demo header-based authentication.

This file is called by API dependencies and permission guards.
It calls membership repositories and turns request headers into a typed actor context.
A junior engineer often trusts raw header values without re-hydrating real tenant and membership state from the database.
"""

from dataclasses import dataclass

from fastapi import Depends, Header
from sqlalchemy.orm import Session

from app.core.enums import PlatformRole, TenantRole
from app.core.exceptions import AppError
from app.db.session import get_db_session
from app.models.tenant import Tenant, TenantMembership, User
from app.repositories.auth_repository import AuthRepository


@dataclass(slots=True)
class ActorContext:
    """Resolved request actor, tenant, and membership context."""

    user: User
    tenant: Tenant
    membership: TenantMembership | None

    @property
    def platform_role(self) -> PlatformRole:
        return self.user.platform_role

    @property
    def tenant_role(self) -> TenantRole | None:
        return self.membership.tenant_role if self.membership else None

    @property
    def employee_id(self) -> str | None:
        return self.membership.employee_id if self.membership else None


def get_actor_context(
    x_demo_user_id: str = Header(...),
    x_demo_tenant_id: str = Header(...),
    session: Session = Depends(get_db_session),
) -> ActorContext:
    """Resolve the active actor and tenant from demo headers."""

    repository = AuthRepository(session)
    user = repository.get_user(x_demo_user_id)
    if not user:
        raise AppError("Unknown demo user", status_code=401)

    tenant = repository.get_tenant(x_demo_tenant_id)
    if not tenant:
        raise AppError("Unknown demo tenant", status_code=401)

    membership = repository.get_membership_for_user_and_tenant(user.id, tenant.id)

    if membership is None and user.platform_role == PlatformRole.NONE:
        raise AppError("User is not a member of the requested tenant", status_code=403)

    # Senior note: allowing platform users to enter tenant context is useful for support,
    # but dangerous if write permissions ever start inheriting from platform role by default.
    return ActorContext(user=user, tenant=tenant, membership=membership)
