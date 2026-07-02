from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_employee
from app.core.database import get_db
from app.models.employee import Employee
from app.models.enums import Role
from app.models.payslip import Payslip
from app.schemas.payslip import DownloadResponse, PayslipListItem
from app.services.storage import generate_presigned_url

router = APIRouter(prefix="/payslips", tags=["payslips"])


@router.get("", response_model=list[PayslipListItem])
async def list_my_payslips(
    year: int | None = Query(default=None),
    employee: Employee = Depends(get_current_active_employee),
    db: AsyncSession = Depends(get_db),
) -> list[Payslip]:
    query = select(Payslip).where(Payslip.employee_id == employee.id)
    if year is not None:
        query = query.where(Payslip.pay_period.like(f"{year}-%"))
    query = query.order_by(Payslip.pay_period.desc())
    return list((await db.execute(query)).scalars().all())


@router.get("/{payslip_id}/download", response_model=DownloadResponse)
async def download_payslip(
    payslip_id: str,
    employee: Employee = Depends(get_current_active_employee),
    db: AsyncSession = Depends(get_db),
) -> DownloadResponse:
    payslip = await db.get(Payslip, payslip_id)
    if payslip is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Payslip not found")
    if payslip.employee_id != employee.id and employee.role != Role.HR_ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Access denied")

    url, expires_at = generate_presigned_url(payslip.file_url)
    return DownloadResponse(url=url, expires_at=expires_at)
