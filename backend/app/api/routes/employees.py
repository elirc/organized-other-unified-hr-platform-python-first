"""Employee HTTP routes.

This file is called by the top-level API router.
It calls employee schemas, auth dependencies, and employee services.
A junior engineer often puts validation and business rules directly in route handlers here.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.auth import ActorContext, get_actor_context
from app.core.responses import success_response
from app.db.session import get_db_session
from app.repositories.audit_repository import AuditRepository
from app.repositories.employee_repository import EmployeeRepository
from app.schemas.employee import EmployeeCreate, EmployeeRead, EmployeeUpdate
from app.services.audit_service import AuditService
from app.services.employee_service import EmployeeService

router = APIRouter(prefix="/employees")


def build_employee_service(session: Session) -> EmployeeService:
    audit_service = AuditService(AuditRepository(session))
    return EmployeeService(EmployeeRepository(session), audit_service)


@router.get("")
def list_employees(
    actor: ActorContext = Depends(get_actor_context),
    session: Session = Depends(get_db_session),
) -> dict:
    service = build_employee_service(session)
    employees = service.list_employees(actor)
    return success_response([EmployeeRead.model_validate(employee).model_dump() for employee in employees])


@router.post("")
def create_employee(
    payload: EmployeeCreate,
    actor: ActorContext = Depends(get_actor_context),
    session: Session = Depends(get_db_session),
) -> dict:
    service = build_employee_service(session)
    employee = service.create_employee(actor, payload)
    return success_response(EmployeeRead.model_validate(employee).model_dump())


@router.get("/{employee_id}")
def get_employee(
    employee_id: str,
    actor: ActorContext = Depends(get_actor_context),
    session: Session = Depends(get_db_session),
) -> dict:
    service = build_employee_service(session)
    employee = service.get_employee(actor, employee_id)
    return success_response(EmployeeRead.model_validate(employee).model_dump())


@router.patch("/{employee_id}")
def update_employee(
    employee_id: str,
    payload: EmployeeUpdate,
    actor: ActorContext = Depends(get_actor_context),
    session: Session = Depends(get_db_session),
) -> dict:
    service = build_employee_service(session)
    employee = service.update_employee(actor, employee_id, payload)
    return success_response(EmployeeRead.model_validate(employee).model_dump())
