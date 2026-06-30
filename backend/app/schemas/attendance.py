import datetime

from app.models.enums import AttendanceStatus, RequestStatus
from app.schemas.base import ORMModel


class AttendanceRead(ORMModel):
    id: str
    employee_id: str
    date: datetime.date
    check_in: datetime.datetime | None
    check_out: datetime.datetime | None
    status: AttendanceStatus
    source: str


class RegularizationRequestRead(ORMModel):
    id: str
    attendance_id: str
    employee_id: str
    reason: str
    status: RequestStatus
    approver_id: str | None
    decided_at: datetime.datetime | None
    created_at: datetime.datetime
