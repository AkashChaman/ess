import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import RequestStatus, request_status_enum
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.employee import Employee


class LeaveType(TimestampMixin, Base):
    __tablename__ = "leave_types"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String, unique=True)
    annual_quota: Mapped[int] = mapped_column(Integer)
    carry_forward_allowed: Mapped[bool] = mapped_column(Boolean, default=False)


class LeaveBalance(TimestampMixin, Base):
    __tablename__ = "leave_balances"
    __table_args__ = (UniqueConstraint("employee_id", "leave_type_id", "year"),)

    id: Mapped[str] = mapped_column(String, primary_key=True)
    employee_id: Mapped[str] = mapped_column(String, ForeignKey("employees.id"))
    leave_type_id: Mapped[str] = mapped_column(String, ForeignKey("leave_types.id"))
    year: Mapped[int] = mapped_column(Integer)
    allocated: Mapped[int] = mapped_column(Integer)
    used: Mapped[int] = mapped_column(Integer, default=0)

    employee: Mapped["Employee"] = relationship("Employee")
    leave_type: Mapped["LeaveType"] = relationship("LeaveType")


class LeaveRequest(TimestampMixin, Base):
    __tablename__ = "leave_requests"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    employee_id: Mapped[str] = mapped_column(String, ForeignKey("employees.id"), index=True)
    leave_type_id: Mapped[str] = mapped_column(String, ForeignKey("leave_types.id"))
    start_date: Mapped[datetime.date] = mapped_column(Date)
    end_date: Mapped[datetime.date] = mapped_column(Date)
    days_count: Mapped[int] = mapped_column(Integer)
    status: Mapped[RequestStatus] = mapped_column(request_status_enum, default=RequestStatus.PENDING, index=True)
    reason: Mapped[str] = mapped_column(String)
    approver_id: Mapped[str | None] = mapped_column(String, ForeignKey("employees.id"))
    decided_at: Mapped[datetime.datetime | None] = mapped_column(DateTime(timezone=True))

    employee: Mapped["Employee"] = relationship("Employee", foreign_keys=[employee_id])
    approver: Mapped["Employee | None"] = relationship("Employee", foreign_keys=[approver_id])
    leave_type: Mapped["LeaveType"] = relationship("LeaveType")
