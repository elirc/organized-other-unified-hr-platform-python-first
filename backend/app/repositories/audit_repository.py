"""Repository for explicit audit log writes.

This file is called by services and job-processing code after sensitive operations.
It calls SQLAlchemy persistence primitives and intentionally does very little beyond storing structured events.
A junior engineer often tries to make audit logging too magical and ends up with partial coverage.
"""

from sqlalchemy.orm import Session

from app.models.audit import AuditLog


class AuditRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, audit_log: AuditLog) -> AuditLog:
        self.session.add(audit_log)
        return audit_log
