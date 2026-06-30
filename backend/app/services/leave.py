import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.ids import generate_id
from app.models.holiday import Holiday
from app.models.leave import LeaveBalance, LeaveType


async def get_holiday_dates(db: AsyncSession, start: datetime.date, end: datetime.date) -> set[datetime.date]:
    result = await db.execute(select(Holiday.date).where(Holiday.date >= start, Holiday.date <= end))
    return set(result.scalars().all())


def count_business_days(start: datetime.date, end: datetime.date, holidays: set[datetime.date]) -> int:
    """Inclusive day count, excluding Saturdays/Sundays and any date in `holidays`."""
    count = 0
    current = start
    while current <= end:
        if current.weekday() < 5 and current not in holidays:
            count += 1
        current += datetime.timedelta(days=1)
    return count


async def get_or_create_balance(
    db: AsyncSession, *, employee_id: str, leave_type: LeaveType, year: int
) -> LeaveBalance:
    """Leave balances aren't pre-allocated by any endpoint in this task's
    scope (no admin "allocate balances" flow exists yet) — lazily creating a
    row seeded from LeaveType.annual_quota the first time it's needed is a
    reasonable default until a real yearly-allocation job exists."""
    result = await db.execute(
        select(LeaveBalance).where(
            LeaveBalance.employee_id == employee_id,
            LeaveBalance.leave_type_id == leave_type.id,
            LeaveBalance.year == year,
        )
    )
    balance = result.scalar_one_or_none()
    if balance is None:
        balance = LeaveBalance(
            id=generate_id("bal"),
            employee_id=employee_id,
            leave_type_id=leave_type.id,
            year=year,
            allocated=leave_type.annual_quota,
            used=0,
        )
        db.add(balance)
        await db.flush()
    return balance
