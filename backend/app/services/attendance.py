import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import AttendanceStatus
from app.models.shift_config import ShiftConfig


async def get_shift_config(db: AsyncSession) -> ShiftConfig:
    """Singleton org-level config (fixed id "default"), lazily created with
    the documented defaults (09:00 / 15min / 4hr) on first read, since no
    seed script populates it."""
    config = await db.get(ShiftConfig, "default")
    if config is None:
        config = ShiftConfig(id="default")
        db.add(config)
        await db.flush()
    return config


def _parse_shift_start(shift_start: str) -> datetime.time:
    hour, minute = shift_start.split(":")
    return datetime.time(int(hour), int(minute))


def compute_checkin_status(check_in: datetime.datetime, config: ShiftConfig) -> AttendanceStatus:
    shift_start = _parse_shift_start(config.shift_start)
    threshold = (
        datetime.datetime.combine(check_in.date(), shift_start) + datetime.timedelta(minutes=config.late_threshold_minutes)
    ).time()
    return AttendanceStatus.PRESENT if check_in.time() <= threshold else AttendanceStatus.LATE


def compute_checkout_status(
    check_in: datetime.datetime, check_out: datetime.datetime, current_status: AttendanceStatus, config: ShiftConfig
) -> AttendanceStatus:
    """HALF_DAY takes precedence over LATE/PRESENT once total hours worked is
    known at checkout — a worker who arrived on time but left after only two
    hours has still only put in a half day."""
    hours_worked = (check_out - check_in).total_seconds() / 3600
    if hours_worked < config.half_day_threshold_hours:
        return AttendanceStatus.HALF_DAY
    return current_status
