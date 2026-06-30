import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_active_employee, require_role
from app.core.database import get_db
from app.core.ids import generate_id
from app.core.time import utcnow
from app.models.attendance import Attendance, RegularizationRequest
from app.models.employee import Employee
from app.models.enums import AttendanceStatus, RequestStatus, Role
from app.models.notification import Notification
from app.schemas.attendance import (
    AttendanceMeResponse,
    AttendanceRead,
    ExceptionRecord,
    MonthlySummary,
    RegularizationCreate,
    RegularizationDecisionRequest,
    RegularizationRequestRead,
)
from app.services.attendance import compute_checkin_status, compute_checkout_status, get_shift_config
from app.services.leave import get_holiday_dates

router = APIRouter(prefix="/attendance", tags=["attendance"])

_REGULARIZATION_LOAD_OPTIONS = (
    selectinload(RegularizationRequest.attendance),
    selectinload(RegularizationRequest.employee),
    selectinload(RegularizationRequest.approver),
)


async def _get_regularization_or_404(db: AsyncSession, request_id: str) -> RegularizationRequest:
    result = await db.execute(
        select(RegularizationRequest).where(RegularizationRequest.id == request_id).options(*_REGULARIZATION_LOAD_OPTIONS)
    )
    reg = result.scalar_one_or_none()
    if reg is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Regularization request not found")
    return reg


async def _scoped_employee_ids(db: AsyncSession, caller: Employee, employee_id_filter: str | None) -> list[str]:
    # Mirrors the leave-approvals scoping precedent (Task 2.2): HR_ADMIN sees
    # the whole org, MANAGER is scoped to direct reports only.
    if caller.role == Role.MANAGER:
        result = await db.execute(select(Employee.id).where(Employee.manager_id == caller.id))
        ids = list(result.scalars().all())
    else:
        result = await db.execute(select(Employee.id))
        ids = list(result.scalars().all())

    if employee_id_filter:
        return [employee_id_filter] if employee_id_filter in ids else []
    return ids


@router.post("/check-in", response_model=AttendanceRead, status_code=status.HTTP_201_CREATED)
async def check_in(
    employee: Employee = Depends(get_current_active_employee),
    db: AsyncSession = Depends(get_db),
) -> Attendance:
    today = datetime.date.today()
    existing = await db.execute(
        select(Attendance).where(Attendance.employee_id == employee.id, Attendance.date == today)
    )
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Already checked in today")

    config = await get_shift_config(db)
    now = utcnow()
    attendance = Attendance(
        id=generate_id("att"),
        employee_id=employee.id,
        date=today,
        check_in=now,
        status=compute_checkin_status(now, config),
        source="WEB",
    )
    db.add(attendance)
    await db.commit()
    await db.refresh(attendance)
    return attendance


@router.post("/check-out", response_model=AttendanceRead)
async def check_out(
    employee: Employee = Depends(get_current_active_employee),
    db: AsyncSession = Depends(get_db),
) -> Attendance:
    today = datetime.date.today()
    result = await db.execute(
        select(Attendance).where(Attendance.employee_id == employee.id, Attendance.date == today)
    )
    attendance = result.scalar_one_or_none()
    if attendance is None or attendance.check_in is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "No check-in recorded for today")
    if attendance.check_out is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Already checked out today")

    config = await get_shift_config(db)
    now = utcnow()
    attendance.check_out = now
    attendance.status = compute_checkout_status(attendance.check_in, now, attendance.status, config)
    await db.commit()
    await db.refresh(attendance)
    return attendance


@router.get("/me", response_model=AttendanceMeResponse)
async def get_my_attendance(
    month: str = Query(pattern=r"^\d{4}-\d{2}$"),
    employee: Employee = Depends(get_current_active_employee),
    db: AsyncSession = Depends(get_db),
) -> AttendanceMeResponse:
    year, month_num = (int(part) for part in month.split("-"))
    month_start = datetime.date(year, month_num, 1)
    next_month = datetime.date(year + (month_num == 12), (month_num % 12) + 1, 1)
    month_end = next_month - datetime.timedelta(days=1)

    result = await db.execute(
        select(Attendance)
        .where(
            Attendance.employee_id == employee.id,
            Attendance.date >= month_start,
            Attendance.date <= month_end,
        )
        .order_by(Attendance.date)
    )
    rows = result.scalars().all()
    recorded_dates = {row.date for row in rows}

    # Absent days aren't materialized as rows — they're computed as business
    # days (weekday, non-holiday) up to yesterday with no Attendance record,
    # reusing the holiday-exclusion logic already built for leave day-counting.
    holidays = await get_holiday_dates(db, month_start, month_end)
    today = datetime.date.today()
    absent_days: list[AttendanceRead] = []
    current = month_start
    while current <= min(month_end, today - datetime.timedelta(days=1)):
        if current.weekday() < 5 and current not in holidays and current not in recorded_dates:
            absent_days.append(
                AttendanceRead(
                    id=f"absent_{employee.id}_{current.isoformat()}",
                    date=current,
                    check_in=None,
                    check_out=None,
                    status=AttendanceStatus.ABSENT,
                    source="SYSTEM",
                )
            )
        current += datetime.timedelta(days=1)

    days = sorted(
        [AttendanceRead.model_validate(row) for row in rows] + absent_days,
        key=lambda d: d.date,
    )
    summary = MonthlySummary(
        present=sum(1 for d in days if d.status == AttendanceStatus.PRESENT),
        absent=sum(1 for d in days if d.status == AttendanceStatus.ABSENT),
        late=sum(1 for d in days if d.status == AttendanceStatus.LATE),
        half_day=sum(1 for d in days if d.status == AttendanceStatus.HALF_DAY),
    )
    return AttendanceMeResponse(days=days, summary=summary)


@router.post("/regularize", response_model=RegularizationRequestRead, status_code=status.HTTP_201_CREATED)
async def submit_regularization(
    body: RegularizationCreate,
    employee: Employee = Depends(get_current_active_employee),
    db: AsyncSession = Depends(get_db),
) -> RegularizationRequest:
    attendance = await db.get(Attendance, body.attendance_id)
    if attendance is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Attendance record not found")
    if attendance.employee_id != employee.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not the owner of this attendance record")

    reg = RegularizationRequest(
        id=generate_id("reg"),
        attendance_id=attendance.id,
        employee_id=employee.id,
        reason=body.reason,
        status=RequestStatus.PENDING,
    )
    db.add(reg)
    await db.commit()
    return await _get_regularization_or_404(db, reg.id)


@router.get("/exceptions", response_model=list[ExceptionRecord])
async def list_exceptions(
    from_: datetime.date = Query(alias="from"),
    to: datetime.date = Query(),
    employee_id: str | None = Query(default=None),
    employee: Employee = Depends(require_role(Role.MANAGER, Role.HR_ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> list[ExceptionRecord]:
    scoped_ids = await _scoped_employee_ids(db, employee, employee_id)
    if not scoped_ids:
        return []

    result = await db.execute(
        select(Attendance)
        .where(
            Attendance.employee_id.in_(scoped_ids),
            Attendance.date >= from_,
            Attendance.date <= to,
        )
        .options(selectinload(Attendance.employee), selectinload(Attendance.regularization_requests))
    )
    attendance_rows = result.scalars().all()

    records: list[ExceptionRecord] = []
    covered: set[tuple[str, datetime.date]] = set()
    for att in attendance_rows:
        covered.add((att.employee_id, att.date))
        pending_reg = next(
            (r for r in att.regularization_requests if r.status == RequestStatus.PENDING), None
        )
        if att.status in (AttendanceStatus.LATE, AttendanceStatus.HALF_DAY) or pending_reg is not None:
            attendance_read = AttendanceRead.model_validate(att)
            brief_employee = {"id": att.employee.id, "name": att.employee.name}
            records.append(
                ExceptionRecord(
                    attendance=attendance_read,
                    employee=brief_employee,
                    regularization=(
                        RegularizationRequestRead(
                            id=pending_reg.id,
                            attendance=attendance_read,
                            employee=brief_employee,
                            reason=pending_reg.reason,
                            status=pending_reg.status,
                            approver=None,
                            decided_at=pending_reg.decided_at,
                            created_at=pending_reg.created_at,
                        )
                        if pending_reg is not None
                        else None
                    ),
                )
            )

    holidays = await get_holiday_dates(db, from_, to)
    today = datetime.date.today()
    employees_result = await db.execute(select(Employee).where(Employee.id.in_(scoped_ids)))
    employees_by_id = {emp.id: emp for emp in employees_result.scalars().all()}

    current = from_
    while current <= min(to, today - datetime.timedelta(days=1)):
        if current.weekday() < 5 and current not in holidays:
            for emp_id in scoped_ids:
                if (emp_id, current) not in covered:
                    emp = employees_by_id[emp_id]
                    records.append(
                        ExceptionRecord(
                            attendance=AttendanceRead(
                                id=f"absent_{emp_id}_{current.isoformat()}",
                                date=current,
                                check_in=None,
                                check_out=None,
                                status=AttendanceStatus.ABSENT,
                                source="SYSTEM",
                            ),
                            employee={"id": emp.id, "name": emp.name},
                            regularization=None,
                        )
                    )
        current += datetime.timedelta(days=1)

    return records


@router.patch("/regularize/{request_id}/decision", response_model=RegularizationRequestRead)
async def decide_regularization(
    request_id: str,
    body: RegularizationDecisionRequest,
    employee: Employee = Depends(require_role(Role.MANAGER, Role.HR_ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> RegularizationRequest:
    reg = await _get_regularization_or_404(db, request_id)
    if reg.status != RequestStatus.PENDING:
        raise HTTPException(status.HTTP_409_CONFLICT, "This request has already been decided")

    is_assigned_approver = reg.employee.manager_id == employee.id
    if not is_assigned_approver and employee.role != Role.HR_ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not the assigned approver for this request")

    reg.status = body.decision
    reg.approver = employee
    reg.decided_at = utcnow()

    if body.decision == RequestStatus.APPROVED:
        # No revised check_in/check_out is captured by RegularizationCreate
        # (it only takes attendance_id + reason per the task prompt), so an
        # approval is treated as accepting the employee's explanation and
        # clearing the exception by marking the day PRESENT.
        reg.attendance.status = AttendanceStatus.PRESENT

    verb = "approved" if body.decision == RequestStatus.APPROVED else "rejected"
    message = f"Your attendance regularization request for {reg.attendance.date} was {verb}."
    if body.comment:
        message += f" Comment: {body.comment}"
    db.add(
        Notification(
            id=generate_id("notif"),
            employee_id=reg.employee_id,
            type="attendance.regularization_decision",
            message=message,
        )
    )

    await db.commit()
    return await _get_regularization_or_404(db, reg.id)
