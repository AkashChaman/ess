from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import DocumentVisibility, document_visibility_enum
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.employee import Employee


class Document(TimestampMixin, Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    employee_id: Mapped[str | None] = mapped_column(String, ForeignKey("employees.id"), index=True)
    type: Mapped[str] = mapped_column(String)
    file_url: Mapped[str] = mapped_column(String)
    uploaded_by: Mapped[str] = mapped_column(String, ForeignKey("employees.id"))
    visibility: Mapped[DocumentVisibility] = mapped_column(
        document_visibility_enum, default=DocumentVisibility.PRIVATE
    )

    employee: Mapped["Employee | None"] = relationship("Employee", foreign_keys=[employee_id])
    uploader: Mapped["Employee"] = relationship("Employee", foreign_keys=[uploaded_by])
