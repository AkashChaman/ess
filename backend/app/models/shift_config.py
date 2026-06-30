from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.mixins import TimestampMixin


class ShiftConfig(TimestampMixin, Base):
    __tablename__ = "shift_config"

    id: Mapped[str] = mapped_column(String, primary_key=True, default="default")
    shift_start: Mapped[str] = mapped_column(String, default="09:00")
    late_threshold_minutes: Mapped[int] = mapped_column(Integer, default=15)
    half_day_threshold_hours: Mapped[int] = mapped_column(Integer, default=4)
