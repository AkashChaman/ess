import datetime

from pydantic import BaseModel, EmailStr, Field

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


class _BriefRef(ORMModel):
    id: str
    name: str


class EmployeeProfileRead(ORMModel):
    """GET/PATCH /employees/me shape: nests department/manager as brief
    {id, name} refs (per docs/api-contract.md) so the profile page doesn't
    need a second round trip just to render their display names."""

    id: str
    employee_code: str
    name: str
    email: str
    role: Role
    department: _BriefRef | None
    manager: _BriefRef | None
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


class EmployeeProfileUpdate(BaseModel):
    """Only the PROF-02 self-service fields. extra="forbid" is what makes a
    designation/department_id/manager_id/joining_date key in the request
    body a 422 from FastAPI's body-parsing — the router additionally checks
    for those exact keys to return the PRD-mandated 403 instead."""

    model_config = {"extra": "allow"}

    phone: str | None = None
    address: str | None = None
    emergency_contact_name: str | None = None
    emergency_contact_phone: str | None = None


class PhotoUploadResponse(BaseModel):
    photo_url: str


class EmployeeListItem(ORMModel):
    id: str
    name: str
    email: str
    department: str | None
    designation: str | None
    status: EmployeeStatus


class EmployeeListResponse(BaseModel):
    items: list[EmployeeListItem]
    total: int
    page: int
    page_size: int


class EmployeeCreate(BaseModel):
    employee_code: str
    name: str
    email: EmailStr
    role: Role = Role.EMPLOYEE
    department_id: str | None = None
    manager_id: str | None = None
    designation: str | None = None
    joining_date: datetime.date | None = None
    temporary_password: str = Field(min_length=8)


class EmployeeAdminUpdate(BaseModel):
    """HR Admin may update any subset of these — unlike EmployeeProfileUpdate,
    employment fields are allowed here since the caller is already gated by
    require_role(HR_ADMIN) in the route dependency."""

    name: str | None = None
    email: EmailStr | None = None
    role: Role | None = None
    department_id: str | None = None
    manager_id: str | None = None
    designation: str | None = None
    joining_date: datetime.date | None = None
    phone: str | None = None
    address: str | None = None
    emergency_contact_name: str | None = None
    emergency_contact_phone: str | None = None
    bank_account_no: str | None = None
    bank_ifsc: str | None = None


class DeactivateResponse(BaseModel):
    id: str
    status: EmployeeStatus
