import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_active_employee, require_role
from app.core.database import get_db
from app.core.ids import generate_id
from app.core.time import utcnow
from app.models.employee import Employee
from app.models.enums import RequestStatus, Role
from app.models.leave import LeaveBalance, LeaveRequest, LeaveType
from app.models.notification import Notification
from app.schemas.leave import (
    CalendarEntry,
    LeaveBalanceRead,
    LeaveDecisionRequest,
    LeaveRequestCreate,
    LeaveRequestListResponse,
    LeaveRequestRead,
)
from app.services.leave import count_business_days, get_holiday_dates, get_or_create_balance

router = APIRouter(prefix="/leave", tags=["leave"])

_REQUEST_LOAD_OPTIONS = (
    selectinload(LeaveRequest.employee),
    selectinload(LeaveRequest.leave_type),
    selectinload(LeaveRequest.approver),
)


async def _get_request_or_404(db: AsyncSession, request_id: str) -> LeaveRequest:
    result = await db.execute(
        select(LeaveRequest).where(LeaveRequest.id == request_id).options(*_REQUEST_LOAD_OPTIONS)
    )
    leave_request = result.scalar_one_or_none()
    if leave_request is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Leave request not found")
    return leave_request


@router.get("/balance", response_model=list[LeaveBalanceRead])
async def get_my_balance(
    employee: Employee = Depends(get_current_active_employee),
    db: AsyncSession = Depends(get_db),
) -> list[LeaveBalance]:
    year = datetime.date.today().year
    leave_types = (await db.execute(select(LeaveType))).scalars().all()
    balances = [
        await get_or_create_balance(db, employee_id=employee.id, leave_type=lt, year=year) for lt in leave_types
    ]
    await db.commit()
    for balance, leave_type in zip(balances, leave_types, strict=True):
        balance.leave_type = leave_type
    return balances


@router.post("/requests", response_model=LeaveRequestRead, status_code=status.HTTP_201_CREATED)
async def create_leave_request(
    body: LeaveRequestCreate,
    employee: Employee = Depends(get_current_active_employee),
    db: AsyncSession = Depends(get_db),
) -> LeaveRequest:
    leave_type = await db.get(LeaveType, body.leave_type_id)
    if leave_type is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Unknown leave_type_id")

    overlap_result = await db.execute(
        select(LeaveRequest).where(
            LeaveRequest.employee_id == employee.id,
            LeaveRequest.status.in_([RequestStatus.PENDING, RequestStatus.APPROVED]),
            LeaveRequest.start_date <= body.end_date,
            LeaveRequest.end_date >= body.start_date,
        )
    )
    if overlap_result.scalar_one_or_none() is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Overlaps an existing pending or approved leave request")

    holidays = await get_holiday_dates(db, body.start_date, body.end_date)
    days_count = count_business_days(body.start_date, body.end_date, holidays)
    if days_count == 0:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Date range contains no working days")

    balance = await get_or_create_balance(
        db, employee_id=employee.id, leave_type=leave_type, year=body.start_date.year
    )
    if days_count > balance.allocated - balance.used:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Requested days exceed remaining leave balance")

    leave_request = LeaveRequest(
        id=generate_id("leave"),
        employee_id=employee.id,
        leave_type_id=leave_type.id,
        start_date=body.start_date,
        end_date=body.end_date,
        days_count=days_count,
        status=RequestStatus.PENDING,
        reason=body.reason,
    )
    db.add(leave_request)
    await db.commit()
    return await _get_request_or_404(db, leave_request.id)


@router.delete("/requests/{request_id}", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_leave_request(
    request_id: str,
    employee: Employee = Depends(get_current_active_employee),
    db: AsyncSession = Depends(get_db),
) -> None:
    leave_request = await _get_request_or_404(db, request_id)
    if leave_request.employee_id != employee.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not the owner of this leave request")

    today = datetime.date.today()
    cancellable = leave_request.status == RequestStatus.PENDING or (
        leave_request.status == RequestStatus.APPROVED and leave_request.start_date > today
    )
    if not cancellable:
        raise HTTPException(status.HTTP_409_CONFLICT, "This request can no longer be cancelled")

    if leave_request.status == RequestStatus.APPROVED:
        balance_result = await db.execute(
            select(LeaveBalance).where(
                LeaveBalance.employee_id == leave_request.employee_id,
                LeaveBalance.leave_type_id == leave_request.leave_type_id,
                LeaveBalance.year == leave_request.start_date.year,
            )
        )
        balance = balance_result.scalar_one_or_none()
        if balance is not None:
            balance.used -= leave_request.days_count

    await db.delete(leave_request)
    await db.commit()


@router.get("/requests", response_model=LeaveRequestListResponse)
async def list_my_requests(
    employee: Employee = Depends(get_current_active_employee),
    db: AsyncSession = Depends(get_db),
    status_filter: RequestStatus | None = Query(default=None, alias="status"),
    year: int | None = None,
    page: int = 1,
    page_size: int = 20,
) -> LeaveRequestListResponse:
    query = select(LeaveRequest).where(LeaveRequest.employee_id == employee.id).options(*_REQUEST_LOAD_OPTIONS)
    count_query = select(func.count()).select_from(LeaveRequest).where(LeaveRequest.employee_id == employee.id)

    if status_filter:
        query = query.where(LeaveRequest.status == status_filter)
        count_query = count_query.where(LeaveRequest.status == status_filter)
    if year:
        year_start, year_end = datetime.date(year, 1, 1), datetime.date(year, 12, 31)
        query = query.where(LeaveRequest.start_date >= year_start, LeaveRequest.start_date <= year_end)
        count_query = count_query.where(LeaveRequest.start_date >= year_start, LeaveRequest.start_date <= year_end)

    total = (await db.execute(count_query)).scalar_one()
    query = query.order_by(LeaveRequest.start_date.desc()).offset((page - 1) * page_size).limit(page_size)
    items = (await db.execute(query)).scalars().all()
    return LeaveRequestListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/approvals", response_model=LeaveRequestListResponse)
async def list_pending_approvals(
    employee: Employee = Depends(require_role(Role.MANAGER, Role.HR_ADMIN)),
    db: AsyncSession = Depends(get_db),
    page: int = 1,
    page_size: int = 20,
) -> LeaveRequestListResponse:
    # HR_ADMIN can decide on any request (PATCH .../decision), so its queue is
    # org-wide; a MANAGER's queue is scoped to direct reports' requests only.
    query = select(LeaveRequest).where(LeaveRequest.status == RequestStatus.PENDING).options(*_REQUEST_LOAD_OPTIONS)
    count_query = select(func.count()).select_from(LeaveRequest).where(LeaveRequest.status == RequestStatus.PENDING)
    if employee.role == Role.MANAGER:
        query = query.join(Employee, LeaveRequest.employee_id == Employee.id).where(
            Employee.manager_id == employee.id
        )
        count_query = count_query.join(Employee, LeaveRequest.employee_id == Employee.id).where(
            Employee.manager_id == employee.id
        )

    total = (await db.execute(count_query)).scalar_one()
    query = query.order_by(LeaveRequest.created_at).offset((page - 1) * page_size).limit(page_size)
    items = (await db.execute(query)).scalars().all()
    return LeaveRequestListResponse(items=items, total=total, page=page, page_size=page_size)


@router.patch("/requests/{request_id}/decision", response_model=LeaveRequestRead)
async def decide_leave_request(
    request_id: str,
    body: LeaveDecisionRequest,
    employee: Employee = Depends(require_role(Role.MANAGER, Role.HR_ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> LeaveRequest:
    leave_request = await _get_request_or_404(db, request_id)
    if leave_request.status != RequestStatus.PENDING:
        raise HTTPException(status.HTTP_409_CONFLICT, "This request has already been decided")

    is_assigned_approver = leave_request.employee.manager_id == employee.id
    if not is_assigned_approver and employee.role != Role.HR_ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not the assigned approver for this request")

    leave_request.status = body.decision
    leave_request.approver = employee
    leave_request.decided_at = utcnow()

    if body.decision == RequestStatus.APPROVED:
        balance = await get_or_create_balance(
            db,
            employee_id=leave_request.employee_id,
            leave_type=leave_request.leave_type,
            year=leave_request.start_date.year,
        )
        balance.used += leave_request.days_count

    verb = "approved" if body.decision == RequestStatus.APPROVED else "rejected"
    message = f"Your leave request ({leave_request.start_date} to {leave_request.end_date}) was {verb}."
    if body.comment:
        message += f" Comment: {body.comment}"
    db.add(
        Notification(
            id=generate_id("notif"),
            employee_id=leave_request.employee_id,
            type="leave.decision",
            message=message,
        )
    )

    await db.commit()
    return await _get_request_or_404(db, leave_request.id)


@router.get("/calendar", response_model=list[CalendarEntry], response_model_exclude_none=True)
async def get_team_calendar(
    from_: datetime.date = Query(alias="from"),
    to: datetime.date = Query(),
    employee: Employee = Depends(get_current_active_employee),
    db: AsyncSession = Depends(get_db),
) -> list[CalendarEntry]:
    result = await db.execute(
        select(LeaveRequest)
        .where(
            LeaveRequest.status == RequestStatus.APPROVED,
            LeaveRequest.start_date <= to,
            LeaveRequest.end_date >= from_,
        )
        .options(*_REQUEST_LOAD_OPTIONS)
    )
    requests = result.scalars().all()

    entries = []
    for req in requests:
        is_owner = req.employee_id == employee.id
        is_manager = req.employee.manager_id == employee.id
        can_see_reason = is_owner or is_manager or employee.role == Role.HR_ADMIN
        entries.append(
            CalendarEntry(
                employee={"id": req.employee.id, "name": req.employee.name},
                start_date=req.start_date,
                end_date=req.end_date,
                leave_type=req.leave_type.name,
                reason=req.reason if can_see_reason else None,
            )
        )
    return entries
