"""Business logic for tenant-scoped employee reads and writes.

This file is called by employee routes.
It calls permission guards, employee repositories, and audit logging.
A junior engineer often validates only foreign-key existence here and misses same-tenant reference requirements.
"""

from app.core.auth import ActorContext
from app.core.enums import AuditAction, PlatformRole, TenantRole
from app.core.exceptions import AppError
from app.core.permissions import require_tenant_role
from app.models.employee import Employee
from app.repositories.employee_repository import EmployeeRepository
from app.schemas.employee import EmployeeCreate, EmployeeUpdate
from app.services.audit_service import AuditService


class EmployeeService:
    def __init__(self, employee_repository: EmployeeRepository, audit_service: AuditService) -> None:
        self.employee_repository = employee_repository
        self.audit_service = audit_service

    def list_employees(self, actor: ActorContext) -> list[Employee]:
        if actor.platform_role not in {PlatformRole.PLATFORM_ADMIN, PlatformRole.PLATFORM_SUPPORT}:
            require_tenant_role(actor, {TenantRole.TENANT_ADMIN, TenantRole.HR_ADMIN, TenantRole.MANAGER})
        return self.employee_repository.list_by_tenant(actor.tenant.id)

    def get_employee(self, actor: ActorContext, employee_id: str) -> Employee:
        employee = self.employee_repository.get_by_id(actor.tenant.id, employee_id)
        if not employee:
            raise AppError("Employee not found", status_code=404)

        if actor.platform_role in {PlatformRole.PLATFORM_ADMIN, PlatformRole.PLATFORM_SUPPORT}:
            return employee
        if actor.tenant_role in {TenantRole.TENANT_ADMIN, TenantRole.HR_ADMIN, TenantRole.MANAGER}:
            return employee
        if actor.employee_id == employee.id:
            return employee

        raise AppError("Tenant permission denied", status_code=403)

    def create_employee(self, actor: ActorContext, payload: EmployeeCreate) -> Employee:
        require_tenant_role(actor, {TenantRole.TENANT_ADMIN, TenantRole.HR_ADMIN})
        self._validate_same_tenant_refs(actor.tenant.id, payload.manager_id, payload.org_unit_id)

        employee = Employee(tenant_id=actor.tenant.id, **payload.model_dump())
        self.employee_repository.create(employee)
        self.employee_repository.flush()
        self.audit_service.record(
            actor=actor,
            action=AuditAction.EMPLOYEE_CREATED,
            entity_type="employee",
            entity_id=employee.id,
            details={"external_id": payload.external_id, "email": payload.email},
        )
        self.employee_repository.commit()
        return employee

    def update_employee(self, actor: ActorContext, employee_id: str, payload: EmployeeUpdate) -> Employee:
        require_tenant_role(actor, {TenantRole.TENANT_ADMIN, TenantRole.HR_ADMIN})
        employee = self.employee_repository.get_by_id(actor.tenant.id, employee_id)
        if not employee:
            raise AppError("Employee not found", status_code=404)

        update_data = payload.model_dump(exclude_unset=True)
        manager_id = update_data.get("manager_id", employee.manager_id)
        org_unit_id = update_data.get("org_unit_id", employee.org_unit_id)
        self._validate_same_tenant_refs(actor.tenant.id, manager_id, org_unit_id, employee_id=employee.id)

        for field, value in update_data.items():
            setattr(employee, field, value)

        self.audit_service.record(
            actor=actor,
            action=AuditAction.EMPLOYEE_UPDATED,
            entity_type="employee",
            entity_id=employee.id,
            details={"changed_fields": sorted(update_data.keys())},
        )
        self.employee_repository.commit()
        return employee

    def _validate_same_tenant_refs(
        self,
        tenant_id: str,
        manager_id: str | None,
        org_unit_id: str | None,
        *,
        employee_id: str | None = None,
    ) -> None:
        if manager_id:
            manager = self.employee_repository.get_by_id(tenant_id, manager_id)
            if not manager:
                raise AppError("Manager must belong to the active tenant", status_code=400)
            if employee_id and manager.id == employee_id:
                raise AppError("Employee cannot manage themselves", status_code=400)

        if org_unit_id:
            org_unit = self.employee_repository.get_org_unit(tenant_id, org_unit_id)
            if not org_unit:
                raise AppError("Org unit must belong to the active tenant", status_code=400)

        # Senior note: manager graph cycles become a real risk as org charts get larger.
        # This demo only blocks self-reference; production code should validate ancestry too.
