"""Repository for tenant-scoped employee and org-unit database access.

This file is called by employee services.
It calls SQLAlchemy queries and is responsible for keeping tenant filters explicit on tenant-owned reads.
A junior engineer often fetches by primary key first and only later checks tenant ownership, which creates leak-prone query paths.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.employee import Employee, OrgUnit


class EmployeeRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list_by_tenant(self, tenant_id: str) -> list[Employee]:
        stmt = select(Employee).where(Employee.tenant_id == tenant_id).order_by(Employee.last_name, Employee.first_name)
        return list(self.session.scalars(stmt))

    def get_by_id(self, tenant_id: str, employee_id: str) -> Employee | None:
        # Tenant scoping stays in the query itself so unauthorized rows never materialize.
        stmt = select(Employee).where(Employee.tenant_id == tenant_id, Employee.id == employee_id)
        return self.session.scalar(stmt)

    def get_org_unit(self, tenant_id: str, org_unit_id: str) -> OrgUnit | None:
        stmt = select(OrgUnit).where(OrgUnit.tenant_id == tenant_id, OrgUnit.id == org_unit_id)
        return self.session.scalar(stmt)

    def create(self, employee: Employee) -> Employee:
        self.session.add(employee)
        return employee

    def flush(self) -> None:
        self.session.flush()

    def commit(self) -> None:
        self.session.commit()
