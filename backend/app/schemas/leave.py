import datetime

from pydantic import BaseModel, computed_field, model_validator

from app.models.enums import RequestStatus
from app.schemas.base import ORMModel


class LeaveTypeRead(ORMModel):
    id: str
    name: str
    annual_quota: int
    carry_forward_allowed: bool


class LeaveTypeCreate(BaseModel):
    name: str
    annual_quota: int
    carry_forward_allowed: bool = False


class LeaveTypeUpdate(BaseModel):
    annual_quota: int | None = None
    carry_forward_allowed: bool | None = None


class LeaveBalanceRead(ORMModel):
    leave_type: LeaveTypeRead
    year: int
    allocated: int
    used: int

    @computed_field
    @property
    def remaining(self) -> int:
        return self.allocated - self.used


class _BriefEmployee(ORMModel):
    id: str
    name: str


class LeaveRequestRead(ORMModel):
    id: str
    employee: _BriefEmployee
    leave_type: LeaveTypeRead
    start_date: datetime.date
    end_date: datetime.date
    days_count: int
    status: RequestStatus
    reason: str
    approver: _BriefEmployee | None
    decided_at: datetime.datetime | None
    created_at: datetime.datetime


class LeaveRequestCreate(BaseModel):
    leave_type_id: str
    start_date: datetime.date
    end_date: datetime.date
    reason: str

    @model_validator(mode="after")
    def _validate_date_order(self) -> "LeaveRequestCreate":
        if self.end_date < self.start_date:
            raise ValueError("end_date cannot be before start_date")
        return self


class LeaveDecisionRequest(BaseModel):
    decision: RequestStatus
    comment: str | None = None

    @model_validator(mode="after")
    def _validate_decision(self) -> "LeaveDecisionRequest":
        if self.decision not in (RequestStatus.APPROVED, RequestStatus.REJECTED):
            raise ValueError("decision must be APPROVED or REJECTED")
        return self


class CalendarEntry(BaseModel):
    """Approved leave for the team-calendar view. `reason` is omitted entirely
    (not just nulled) for viewers who are neither the owner nor the employee's
    manager/HR_ADMIN, per LEAV-06."""

    employee: _BriefEmployee
    start_date: datetime.date
    end_date: datetime.date
    leave_type: str
    reason: str | None = None


class LeaveRequestListResponse(BaseModel):
    items: list[LeaveRequestRead]
    total: int
    page: int
    page_size: int


class HolidayRead(ORMModel):
    id: str
    date: datetime.date
    name: str


class HolidayCreate(BaseModel):
    date: datetime.date
    name: str
