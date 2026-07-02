import csv
import datetime
import io

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import require_role
from app.core.database import get_db
from app.core.ids import generate_id
from app.core.security import hash_password
from app.core.time import utcnow
from app.models.attendance import Attendance, RegularizationRequest
from app.models.audit_log import AuditLog
from app.models.department import Department
from app.models.document import Document
from app.models.employee import Employee
from app.models.enums import AttendanceStatus, EmployeeStatus, RequestStatus, Role
from app.models.holiday import Holiday
from app.models.leave import LeaveRequest, LeaveType
from app.models.notification import Notification
from app.models.payslip import Payslip
from app.models.shift_config import ShiftConfig
from app.schemas.attendance import ShiftConfigRead, ShiftConfigUpdate
from app.schemas.audit_log import AuditLogRead
from app.schemas.document import DocumentListItem
from app.schemas.employee import (
    DeactivateResponse,
    EmployeeAdminUpdate,
    EmployeeCreate,
    EmployeeListItem,
    EmployeeListResponse,
    EmployeeRead,
)
from app.schemas.leave import HolidayCreate, HolidayRead, LeaveTypeCreate, LeaveTypeRead, LeaveTypeUpdate
from app.schemas.payslip import BulkUploadRequest, BulkUploadResponse
from app.services.attendance import get_shift_config
from app.services.payslip import generate_payslip_pdf
from app.services.storage import upload_payslip_pdf

router = APIRouter(prefix="/admin", tags=["admin"])

_hr_admin_only = require_role(Role.HR_ADMIN)


async def _get_employee_or_404(db: AsyncSession, employee_id: str) -> Employee:
    employee = await db.get(Employee, employee_id)
    if employee is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Employee not found")
    return employee


async def _write_audit_log(
    db: AsyncSession,
    *,
    actor_id: str,
    action: str,
    entity: str = "Employee",
    entity_id: str,
    metadata: dict | None = None,
) -> None:
    db.add(
        AuditLog(
            id=generate_id("audit"),
            actor_id=actor_id,
            action=action,
            entity=entity,
            entity_id=entity_id,
            metadata_=metadata,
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


@router.get("/employees/export-csv")
async def export_employees_csv(
    db: AsyncSession = Depends(get_db),
    _employee: Employee = Depends(_hr_admin_only),
    search: str | None = None,
    department_id: str | None = None,
    designation: str | None = None,
    status_filter: EmployeeStatus | None = None,
) -> StreamingResponse:
    query = select(Employee).options(selectinload(Employee.department))

    if search:
        like = f"%{search}%"
        query = query.where((Employee.name.ilike(like)) | (Employee.email.ilike(like)))
    if department_id:
        query = query.where(Employee.department_id == department_id)
    if designation:
        query = query.where(Employee.designation == designation)
    if status_filter:
        query = query.where(Employee.status == status_filter)

    employees = (await db.execute(query.order_by(Employee.name))).scalars().all()

    buf = io.StringIO()
    writer = csv.DictWriter(
        buf,
        fieldnames=["id", "employee_code", "name", "email", "department", "designation", "status", "joining_date"],
    )
    writer.writeheader()
    for e in employees:
        writer.writerow({
            "id": e.id,
            "employee_code": e.employee_code,
            "name": e.name,
            "email": e.email,
            "department": e.department.name if e.department else "",
            "designation": e.designation or "",
            "status": e.status.value,
            "joining_date": str(e.joining_date) if e.joining_date else "",
        })

    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=employees.csv"},
    )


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


@router.get("/leave-types", response_model=list[LeaveTypeRead])
async def list_leave_types(
    db: AsyncSession = Depends(get_db),
    _employee: Employee = Depends(_hr_admin_only),
) -> list[LeaveType]:
    return (await db.execute(select(LeaveType).order_by(LeaveType.name))).scalars().all()


@router.post("/leave-types", response_model=LeaveTypeRead, status_code=status.HTTP_201_CREATED)
async def create_leave_type(
    body: LeaveTypeCreate,
    db: AsyncSession = Depends(get_db),
    _employee: Employee = Depends(_hr_admin_only),
) -> LeaveType:
    existing = await db.execute(select(LeaveType).where(LeaveType.name == body.name))
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "A leave type with this name already exists")

    leave_type = LeaveType(
        id=generate_id("leavetype"),
        name=body.name,
        annual_quota=body.annual_quota,
        carry_forward_allowed=body.carry_forward_allowed,
    )
    db.add(leave_type)
    await db.commit()
    await db.refresh(leave_type)
    return leave_type


@router.patch("/leave-types/{leave_type_id}", response_model=LeaveTypeRead)
async def update_leave_type(
    leave_type_id: str,
    body: LeaveTypeUpdate,
    db: AsyncSession = Depends(get_db),
    _employee: Employee = Depends(_hr_admin_only),
) -> LeaveType:
    leave_type = await db.get(LeaveType, leave_type_id)
    if leave_type is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Leave type not found")

    update_data = body.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(leave_type, field, value)

    await db.commit()
    await db.refresh(leave_type)
    return leave_type


# Holiday calendar management — not in the original task prompt's endpoint
# list, but LEAV-02's "weekends/configured holidays excluded from day count"
# has nothing to configure those holidays without it (see PROGRESS.md Task
# 2.2 notes for the schema-change rationale).
@router.get("/holidays", response_model=list[HolidayRead])
async def list_holidays(
    db: AsyncSession = Depends(get_db),
    _employee: Employee = Depends(_hr_admin_only),
) -> list[Holiday]:
    return (await db.execute(select(Holiday).order_by(Holiday.date))).scalars().all()


@router.post("/holidays", response_model=HolidayRead, status_code=status.HTTP_201_CREATED)
async def create_holiday(
    body: HolidayCreate,
    db: AsyncSession = Depends(get_db),
    _employee: Employee = Depends(_hr_admin_only),
) -> Holiday:
    existing = await db.execute(select(Holiday).where(Holiday.date == body.date))
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "A holiday is already configured for this date")

    holiday = Holiday(id=generate_id("holiday"), date=body.date, name=body.name)
    db.add(holiday)
    await db.commit()
    await db.refresh(holiday)
    return holiday


@router.delete("/holidays/{holiday_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_holiday(
    holiday_id: str,
    db: AsyncSession = Depends(get_db),
    _employee: Employee = Depends(_hr_admin_only),
) -> None:
    holiday = await db.get(Holiday, holiday_id)
    if holiday is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Holiday not found")
    await db.delete(holiday)
    await db.commit()


# Shift config — per ATT-05's "late arrival threshold and shift timing
# configurable by HR Admin", shape matches docs/api-contract.md's
# already-"(inferred)" GET/PATCH /admin/attendance/shift-config endpoints.
@router.get("/attendance/shift-config", response_model=ShiftConfigRead)
async def get_shift_config_route(
    db: AsyncSession = Depends(get_db),
    _employee: Employee = Depends(_hr_admin_only),
) -> ShiftConfig:
    config = await get_shift_config(db)
    await db.commit()
    return config


@router.patch("/attendance/shift-config", response_model=ShiftConfigRead)
async def update_shift_config_route(
    body: ShiftConfigUpdate,
    db: AsyncSession = Depends(get_db),
    _employee: Employee = Depends(_hr_admin_only),
) -> ShiftConfig:
    config = await get_shift_config(db)
    update_data = body.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(config, field, value)
    await db.commit()
    await db.refresh(config)
    return config


@router.post("/payslips/bulk-upload", response_model=BulkUploadResponse, status_code=status.HTTP_201_CREATED)
async def bulk_upload_payslips(
    body: BulkUploadRequest,
    db: AsyncSession = Depends(get_db),
    _actor: Employee = Depends(_hr_admin_only),
) -> BulkUploadResponse:
    # Phase 1 — validate all employee_ids before touching the DB or generating
    # PDFs (all-or-nothing: one bad ID aborts the whole batch, PAY-02).
    employee_map: dict[str, Employee] = {}
    unknown_ids: list[str] = []
    for row in body.rows:
        if row.employee_id in employee_map:
            continue
        emp = await db.get(Employee, row.employee_id)
        if emp is None:
            unknown_ids.append(row.employee_id)
        else:
            employee_map[row.employee_id] = emp

    if unknown_ids:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"message": "Unknown employee_id(s) — no rows committed", "unknown_ids": unknown_ids},
        )

    # Check for duplicates within this pay period (unique constraint is
    # employee_id + pay_period); surface pre-flight rather than letting the
    # DB raise an integrity error mid-batch.
    existing = (
        await db.execute(
            select(Payslip.employee_id).where(
                Payslip.pay_period == body.pay_period,
                Payslip.employee_id.in_(list(employee_map.keys())),
            )
        )
    ).scalars().all()
    if existing:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            detail={
                "message": f"Payslips already exist for pay_period '{body.pay_period}'",
                "duplicate_employee_ids": list(existing),
            },
        )

    # Phase 2 — generate PDFs, upload, insert rows + notifications.
    published_at = utcnow()
    payslip_ids: list[str] = []

    for row in body.rows:
        emp = employee_map[row.employee_id]
        payslip_id = generate_id("pay")

        pdf_bytes = generate_payslip_pdf(
            employee_name=emp.name,
            employee_code=emp.employee_code,
            pay_period=body.pay_period,
            gross=row.gross,
            deductions=row.deductions,
            net_pay=row.net_pay,
        )
        # Store the S3 key (not a public URL) so the download endpoint can
        # generate a short-lived presigned URL each time.
        s3_key = f"payslips/{body.pay_period}/{payslip_id}.pdf"
        upload_payslip_pdf(s3_key, pdf_bytes)

        db.add(
            Payslip(
                id=payslip_id,
                employee_id=emp.id,
                pay_period=body.pay_period,
                gross=row.gross,
                deductions=row.deductions,
                net_pay=row.net_pay,
                file_url=s3_key,
                published_at=published_at,
            )
        )
        db.add(
            Notification(
                id=generate_id("notif"),
                employee_id=emp.id,
                type="payslip.published",
                message=f"Your payslip for {body.pay_period} has been published.",
            )
        )
        payslip_ids.append(payslip_id)

    await _write_audit_log(
        db,
        actor_id=_actor.id,
        action="payslip.bulk_upload",
        entity="Payslip",
        entity_id=body.pay_period,
        metadata={"pay_period": body.pay_period, "count": len(payslip_ids)},
    )
    await db.commit()
    return BulkUploadResponse(pay_period=body.pay_period, created_count=len(payslip_ids), payslip_ids=payslip_ids)


# Admin document list — lets HR Admin browse any employee's vault or the full
# org-wide list. The employee-facing GET /documents endpoint only shows docs
# visible to the caller; this is the admin-scoped counterpart.
@router.get("/documents", response_model=list[DocumentListItem])
async def list_documents_admin(
    employee_id: str | None = None,
    _actor: Employee = Depends(_hr_admin_only),
    db: AsyncSession = Depends(get_db),
) -> list[Document]:
    query = select(Document)
    if employee_id is not None:
        query = query.where(Document.employee_id == employee_id)
    return list((await db.execute(query.order_by(Document.created_at.desc()))).scalars().all())


# ── Dashboard ─────────────────────────────────────────────────────────────────

class DashboardKPIs(BaseModel):
    total_headcount: int
    active_count: int
    deactivated_count: int
    pending_leave_approvals: int
    pending_regularizations: int
    today_attendance_percentage: float


@router.get("/dashboard", response_model=DashboardKPIs)
async def get_dashboard(
    _actor: Employee = Depends(_hr_admin_only),
    db: AsyncSession = Depends(get_db),
) -> DashboardKPIs:
    today = datetime.date.today()

    total = (await db.execute(select(func.count()).select_from(Employee))).scalar_one()
    active = (
        await db.execute(select(func.count()).select_from(Employee).where(Employee.status == EmployeeStatus.ACTIVE))
    ).scalar_one()
    deactivated = (
        await db.execute(select(func.count()).select_from(Employee).where(Employee.status == EmployeeStatus.DEACTIVATED))
    ).scalar_one()

    pending_leave = (
        await db.execute(
            select(func.count()).select_from(LeaveRequest).where(LeaveRequest.status == RequestStatus.PENDING)
        )
    ).scalar_one()

    pending_reg = (
        await db.execute(
            select(func.count()).select_from(RegularizationRequest).where(
                RegularizationRequest.status == RequestStatus.PENDING
            )
        )
    ).scalar_one()

    # Today's attendance: employees who have checked in today / active headcount
    checked_in_today = (
        await db.execute(
            select(func.count()).select_from(Attendance).where(
                Attendance.date == today,
                Attendance.status != AttendanceStatus.ABSENT,
            )
        )
    ).scalar_one()
    today_pct = (checked_in_today / active * 100) if active > 0 else 0.0

    return DashboardKPIs(
        total_headcount=total,
        active_count=active,
        deactivated_count=deactivated,
        pending_leave_approvals=pending_leave,
        pending_regularizations=pending_reg,
        today_attendance_percentage=round(today_pct, 1),
    )


# ── Audit log ─────────────────────────────────────────────────────────────────

class AuditLogPage(BaseModel):
    items: list[AuditLogRead]
    total: int
    page: int
    page_size: int


@router.get("/audit-log", response_model=AuditLogPage)
async def list_audit_log(
    _actor: Employee = Depends(_hr_admin_only),
    db: AsyncSession = Depends(get_db),
    entity: str | None = None,
    date_from: datetime.date | None = Query(default=None),
    date_to: datetime.date | None = Query(default=None),
    page: int = 1,
    page_size: int = 20,
) -> AuditLogPage:
    base = select(AuditLog)
    count_base = select(func.count()).select_from(AuditLog)

    if entity:
        base = base.where(AuditLog.entity == entity)
        count_base = count_base.where(AuditLog.entity == entity)
    if date_from:
        dt_from = datetime.datetime.combine(date_from, datetime.time.min)
        base = base.where(AuditLog.timestamp >= dt_from)
        count_base = count_base.where(AuditLog.timestamp >= dt_from)
    if date_to:
        dt_to = datetime.datetime.combine(date_to, datetime.time.max)
        base = base.where(AuditLog.timestamp <= dt_to)
        count_base = count_base.where(AuditLog.timestamp <= dt_to)

    total = (await db.execute(count_base)).scalar_one()
    rows = (
        await db.execute(
            base.order_by(AuditLog.timestamp.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()

    return AuditLogPage(
        items=[AuditLogRead.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
    )
