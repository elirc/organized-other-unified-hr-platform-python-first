"""Service for constructing audit log records from actor and entity context.

This file is called by write-side domain services and the integration processor.
It calls the audit repository and keeps audit payload shape consistent.
A junior engineer often logs only a message string, which makes audit records hard to query later.
"""

from app.core.auth import ActorContext
from app.core.enums import AuditAction
from app.models.audit import AuditLog
from app.repositories.audit_repository import AuditRepository


class AuditService:
    def __init__(self, audit_repository: AuditRepository) -> None:
        self.audit_repository = audit_repository

    def record(
        self,
        *,
        actor: ActorContext,
        action: AuditAction,
        entity_type: str,
        entity_id: str,
        details: dict | None = None,
    ) -> AuditLog:
        audit_log = AuditLog(
            tenant_id=actor.tenant.id,
            actor_user_id=actor.user.id,
            actor_membership_id=actor.membership.id if actor.membership else None,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details,
        )
        return self.audit_repository.create(audit_log)
