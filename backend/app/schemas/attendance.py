import datetime

from pydantic import BaseModel

from app.models.enums import AttendanceStatus, RequestStatus
from app.schemas.base import ORMModel


class AttendanceRead(ORMModel):
    id: str
    date: datetime.date
    check_in: datetime.datetime | None
    check_out: datetime.datetime | None
    status: AttendanceStatus
    source: str


class MonthlySummary(BaseModel):
    present: int
    absent: int
    late: int
    half_day: int


class AttendanceMeResponse(BaseModel):
    days: list[AttendanceRead]
    summary: MonthlySummary


class RegularizationCreate(BaseModel):
    attendance_id: str
    reason: str


class _BriefEmployee(ORMModel):
    id: str
    name: str


class RegularizationRequestRead(ORMModel):
    id: str
    attendance: AttendanceRead
    employee: _BriefEmployee
    reason: str
    status: RequestStatus
    approver: _BriefEmployee | None
    decided_at: datetime.datetime | None
    created_at: datetime.datetime


class RegularizationDecisionRequest(BaseModel):
    decision: RequestStatus
    comment: str | None = None


class ExceptionRecord(BaseModel):
    attendance: AttendanceRead
    employee: _BriefEmployee
    regularization: RegularizationRequestRead | None = None


class ShiftConfigRead(BaseModel):
    shift_start: str
    late_threshold_minutes: int
    half_day_threshold_hours: int


class ShiftConfigUpdate(BaseModel):
    shift_start: str | None = None
    late_threshold_minutes: int | None = None
    half_day_threshold_hours: int | None = None
