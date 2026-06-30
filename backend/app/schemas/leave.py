import datetime

from pydantic import computed_field

from app.models.enums import RequestStatus
from app.schemas.base import ORMModel


class LeaveTypeRead(ORMModel):
    id: str
    name: str
    annual_quota: int
    carry_forward_allowed: bool


class LeaveBalanceRead(ORMModel):
    id: str
    employee_id: str
    leave_type_id: str
    year: int
    allocated: int
    used: int

    @computed_field
    @property
    def remaining(self) -> int:
        return self.allocated - self.used


class LeaveRequestRead(ORMModel):
    id: str
    employee_id: str
    leave_type_id: str
    start_date: datetime.date
    end_date: datetime.date
    days_count: int
    status: RequestStatus
    reason: str
    approver_id: str | None
    decided_at: datetime.datetime | None
    created_at: datetime.datetime
