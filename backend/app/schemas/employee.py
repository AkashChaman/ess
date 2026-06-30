import datetime

from app.models.enums import EmployeeStatus, Role
from app.schemas.base import ORMModel


class EmployeeRead(ORMModel):
    """Public-facing employee shape. Deliberately excludes password_hash,
    failed_login_attempts, locked_until, and password_reset_* — those are
    internal auth state and must never be serialized in an API response."""

    id: str
    employee_code: str
    name: str
    email: str
    role: Role
    department_id: str | None
    manager_id: str | None
    designation: str | None
    joining_date: datetime.date | None
    status: EmployeeStatus
    must_change_password: bool
    phone: str | None
    address: str | None
    emergency_contact_name: str | None
    emergency_contact_phone: str | None
    photo_url: str | None
    bank_account_no: str | None
    bank_ifsc: str | None
    created_at: datetime.datetime
    updated_at: datetime.datetime
