import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Date, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import AttendanceStatus, RequestStatus, attendance_status_enum, request_status_enum
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.employee import Employee


class Attendance(TimestampMixin, Base):
    __tablename__ = "attendance"
    __table_args__ = (UniqueConstraint("employee_id", "date"),)

    id: Mapped[str] = mapped_column(String, primary_key=True)
    employee_id: Mapped[str] = mapped_column(String, ForeignKey("employees.id"), index=True)
    date: Mapped[datetime.date] = mapped_column(Date)
    check_in: Mapped[datetime.datetime | None] = mapped_column(DateTime())
    check_out: Mapped[datetime.datetime | None] = mapped_column(DateTime())
    status: Mapped[AttendanceStatus] = mapped_column(attendance_status_enum)
    source: Mapped[str] = mapped_column(String, default="WEB")

    employee: Mapped["Employee"] = relationship("Employee")
    regularization_requests: Mapped[list["RegularizationRequest"]] = relationship(
        "RegularizationRequest", back_populates="attendance"
    )


class RegularizationRequest(TimestampMixin, Base):
    __tablename__ = "regularization_requests"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    attendance_id: Mapped[str] = mapped_column(String, ForeignKey("attendance.id"))
    employee_id: Mapped[str] = mapped_column(String, ForeignKey("employees.id"), index=True)
    reason: Mapped[str] = mapped_column(String)
    status: Mapped[RequestStatus] = mapped_column(request_status_enum, default=RequestStatus.PENDING, index=True)
    approver_id: Mapped[str | None] = mapped_column(String, ForeignKey("employees.id"))
    decided_at: Mapped[datetime.datetime | None] = mapped_column(DateTime())

    attendance: Mapped["Attendance"] = relationship("Attendance", back_populates="regularization_requests")
    employee: Mapped["Employee"] = relationship("Employee", foreign_keys=[employee_id])
    approver: Mapped["Employee | None"] = relationship("Employee", foreign_keys=[approver_id])
