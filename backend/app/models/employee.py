import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import EmployeeStatus, Role, employee_status_enum, role_enum
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.department import Department


class Employee(TimestampMixin, Base):
    __tablename__ = "employees"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    employee_code: Mapped[str] = mapped_column(String, unique=True)
    name: Mapped[str] = mapped_column(String, index=True)
    email: Mapped[str] = mapped_column(String, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String)
    role: Mapped[Role] = mapped_column(role_enum, default=Role.EMPLOYEE)
    department_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("departments.id"), index=True
    )
    manager_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("employees.id"), index=True
    )
    designation: Mapped[str | None] = mapped_column(String, index=True)
    joining_date: Mapped[datetime.date | None] = mapped_column(Date)
    status: Mapped[EmployeeStatus] = mapped_column(
        employee_status_enum, default=EmployeeStatus.ACTIVE, index=True
    )

    must_change_password: Mapped[bool] = mapped_column(Boolean, default=True)
    failed_login_attempts: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime.datetime | None] = mapped_column(DateTime())
    password_reset_token: Mapped[str | None] = mapped_column(String, unique=True)
    password_reset_expires: Mapped[datetime.datetime | None] = mapped_column(DateTime())

    phone: Mapped[str | None] = mapped_column(String)
    address: Mapped[str | None] = mapped_column(String)
    emergency_contact_name: Mapped[str | None] = mapped_column(String)
    emergency_contact_phone: Mapped[str | None] = mapped_column(String)
    photo_url: Mapped[str | None] = mapped_column(String)
    bank_account_no: Mapped[str | None] = mapped_column(String)
    bank_ifsc: Mapped[str | None] = mapped_column(String)

    department: Mapped["Department | None"] = relationship(
        "Department", foreign_keys=[department_id], back_populates="employees"
    )
    manager: Mapped["Employee | None"] = relationship(
        "Employee", remote_side=[id], foreign_keys=[manager_id], back_populates="direct_reports"
    )
    direct_reports: Mapped[list["Employee"]] = relationship(
        "Employee", foreign_keys=[manager_id], back_populates="manager"
    )
