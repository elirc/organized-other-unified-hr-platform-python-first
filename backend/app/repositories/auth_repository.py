"""Repository for identity and membership lookups during session resolution.

This file is called by auth/session dependencies.
It calls SQLAlchemy query primitives and keeps auth-related DB access out of request glue code.
A junior engineer often mixes DB queries directly into dependency functions and makes auth harder to test.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.tenant import Tenant, TenantMembership, User


class AuthRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_user(self, user_id: str) -> User | None:
        return self.session.get(User, user_id)

    def get_tenant(self, tenant_id: str) -> Tenant | None:
        return self.session.get(Tenant, tenant_id)

    def get_membership_for_user_and_tenant(self, user_id: str, tenant_id: str) -> TenantMembership | None:
        return self.session.scalar(
            select(TenantMembership).where(
                TenantMembership.user_id == user_id,
                TenantMembership.tenant_id == tenant_id,
                TenantMembership.is_active.is_(True),
            )
        )
