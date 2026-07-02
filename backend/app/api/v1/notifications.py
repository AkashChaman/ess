from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_employee
from app.core.database import get_db
from app.core.time import utcnow
from app.models.employee import Employee
from app.models.notification import Notification
from app.schemas.notification import NotificationRead

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=list[NotificationRead])
async def list_notifications(
    employee: Employee = Depends(get_current_active_employee),
    db: AsyncSession = Depends(get_db),
) -> list[Notification]:
    rows = (
        await db.execute(
            select(Notification)
            .where(Notification.employee_id == employee.id)
            .order_by(Notification.created_at.desc())
        )
    ).scalars().all()
    return list(rows)


@router.patch("/read-all", status_code=status.HTTP_204_NO_CONTENT)
async def mark_all_read(
    employee: Employee = Depends(get_current_active_employee),
    db: AsyncSession = Depends(get_db),
) -> None:
    await db.execute(
        update(Notification)
        .where(
            Notification.employee_id == employee.id,
            Notification.read_at.is_(None),
        )
        .values(read_at=utcnow())
    )
    await db.commit()


@router.patch("/{notification_id}/read", response_model=NotificationRead)
async def mark_read(
    notification_id: str,
    employee: Employee = Depends(get_current_active_employee),
    db: AsyncSession = Depends(get_db),
) -> Notification:
    notif = await db.get(Notification, notification_id)
    if notif is None or notif.employee_id != employee.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Notification not found")
    if notif.read_at is None:
        notif.read_at = utcnow()
        await db.commit()
        await db.refresh(notif)
    return notif
