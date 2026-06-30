from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import require_role
from app.core.database import get_db
from app.core.ids import generate_id
from app.core.security import hash_password
from app.models.audit_log import AuditLog
from app.models.department import Department
from app.models.employee import Employee
from app.models.enums import EmployeeStatus, Role
from app.schemas.employee import (
    DeactivateResponse,
    EmployeeAdminUpdate,
    EmployeeCreate,
    EmployeeListItem,
    EmployeeListResponse,
    EmployeeRead,
)

router = APIRouter(prefix="/admin", tags=["admin"])

_hr_admin_only = require_role(Role.HR_ADMIN)


async def _get_employee_or_404(db: AsyncSession, employee_id: str) -> Employee:
    employee = await db.get(Employee, employee_id)
    if employee is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Employee not found")
    return employee


async def _write_audit_log(db: AsyncSession, *, actor_id: str, action: str, entity_id: str) -> None:
    db.add(
        AuditLog(
            id=generate_id("audit"),
            actor_id=actor_id,
            action=action,
            entity="Employee",
            entity_id=entity_id,
        )
    )


@router.get("/employees", response_model=EmployeeListResponse)
async def list_employees(
    db: AsyncSession = Depends(get_db),
    _employee: Employee = Depends(_hr_admin_only),
    search: str | None = None,
    department_id: str | None = None,
    designation: str | None = None,
    status_filter: EmployeeStatus | None = None,
    page: int = 1,
    page_size: int = 20,
) -> EmployeeListResponse:
    query = select(Employee).options(selectinload(Employee.department))
    count_query = select(func.count()).select_from(Employee)

    if search:
        like = f"%{search}%"
        query = query.where((Employee.name.ilike(like)) | (Employee.email.ilike(like)))
        count_query = count_query.where((Employee.name.ilike(like)) | (Employee.email.ilike(like)))
    if department_id:
        query = query.where(Employee.department_id == department_id)
        count_query = count_query.where(Employee.department_id == department_id)
    if designation:
        query = query.where(Employee.designation == designation)
        count_query = count_query.where(Employee.designation == designation)
    if status_filter:
        query = query.where(Employee.status == status_filter)
        count_query = count_query.where(Employee.status == status_filter)

    total = (await db.execute(count_query)).scalar_one()
    query = query.order_by(Employee.name).offset((page - 1) * page_size).limit(page_size)
    employees = (await db.execute(query)).scalars().all()

    items = [
        EmployeeListItem(
            id=e.id,
            name=e.name,
            email=e.email,
            department=e.department.name if e.department else None,
            designation=e.designation,
            status=e.status,
        )
        for e in employees
    ]
    return EmployeeListResponse(items=items, total=total, page=page, page_size=page_size)


@router.post("/employees", response_model=EmployeeRead, status_code=status.HTTP_201_CREATED)
async def create_employee(
    body: EmployeeCreate,
    db: AsyncSession = Depends(get_db),
    actor: Employee = Depends(_hr_admin_only),
) -> Employee:
    existing = await db.execute(select(Employee).where(Employee.email == body.email))
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already in use")

    if body.department_id is not None and await db.get(Department, body.department_id) is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Unknown department_id")
    if body.manager_id is not None and await db.get(Employee, body.manager_id) is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Unknown manager_id")

    employee = Employee(
        id=generate_id("emp"),
        employee_code=body.employee_code,
        name=body.name,
        email=body.email,
        password_hash=hash_password(body.temporary_password),
        role=body.role,
        department_id=body.department_id,
        manager_id=body.manager_id,
        designation=body.designation,
        joining_date=body.joining_date,
        must_change_password=True,
    )
    db.add(employee)
    await _write_audit_log(db, actor_id=actor.id, action="employee.create", entity_id=employee.id)
    await db.commit()
    await db.refresh(employee)
    return employee


@router.patch("/employees/{employee_id}", response_model=EmployeeRead)
async def update_employee(
    employee_id: str,
    body: EmployeeAdminUpdate,
    db: AsyncSession = Depends(get_db),
    actor: Employee = Depends(_hr_admin_only),
) -> Employee:
    employee = await _get_employee_or_404(db, employee_id)

    update_data = body.model_dump(exclude_unset=True)
    role_changed = "role" in update_data and update_data["role"] != employee.role

    if "email" in update_data and update_data["email"] != employee.email:
        existing = await db.execute(select(Employee).where(Employee.email == update_data["email"]))
        if existing.scalar_one_or_none() is not None:
            raise HTTPException(status.HTTP_409_CONFLICT, "Email already in use")
    if "department_id" in update_data and update_data["department_id"] is not None:
        if await db.get(Department, update_data["department_id"]) is None:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Unknown department_id")
    if "manager_id" in update_data and update_data["manager_id"] is not None:
        if await db.get(Employee, update_data["manager_id"]) is None:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Unknown manager_id")

    for field, value in update_data.items():
        setattr(employee, field, value)

    if role_changed:
        await _write_audit_log(db, actor_id=actor.id, action="employee.role_change", entity_id=employee.id)

    await db.commit()
    await db.refresh(employee)
    return employee


@router.post("/employees/{employee_id}/deactivate", response_model=DeactivateResponse)
async def deactivate_employee(
    employee_id: str,
    db: AsyncSession = Depends(get_db),
    actor: Employee = Depends(_hr_admin_only),
) -> DeactivateResponse:
    employee = await _get_employee_or_404(db, employee_id)
    employee.status = EmployeeStatus.DEACTIVATED
    await _write_audit_log(db, actor_id=actor.id, action="employee.deactivate", entity_id=employee.id)
    await db.commit()
    return DeactivateResponse(id=employee.id, status=employee.status)
