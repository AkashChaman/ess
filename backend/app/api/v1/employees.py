from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_active_employee
from app.core.database import get_db
from app.models.employee import Employee
from app.schemas.employee import EmployeeProfileRead, EmployeeProfileUpdate, PhotoUploadResponse
from app.services.storage import InvalidPhotoError, upload_employee_photo

router = APIRouter(prefix="/employees", tags=["employees"])

# Employment fields PROF-04 reserves for HR Admin only — present in the
# PATCH /employees/me body from a non-admin caller => 403.
_EMPLOYMENT_FIELDS = {"designation", "department_id", "manager_id", "joining_date", "role", "status", "employee_code"}


async def _get_profile_with_relations(db: AsyncSession, employee_id: str) -> Employee:
    result = await db.execute(
        select(Employee)
        .where(Employee.id == employee_id)
        .options(selectinload(Employee.department), selectinload(Employee.manager))
    )
    return result.scalar_one()


@router.get("/me", response_model=EmployeeProfileRead)
async def get_my_profile(
    employee: Employee = Depends(get_current_active_employee),
    db: AsyncSession = Depends(get_db),
) -> Employee:
    return await _get_profile_with_relations(db, employee.id)


@router.patch("/me", response_model=EmployeeProfileRead)
async def update_my_profile(
    body: EmployeeProfileUpdate,
    request: Request,
    employee: Employee = Depends(get_current_active_employee),
    db: AsyncSession = Depends(get_db),
) -> Employee:
    raw_body = await request.json()
    disallowed = _EMPLOYMENT_FIELDS & raw_body.keys()
    if disallowed:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            f"Employment fields are managed by HR: {', '.join(sorted(disallowed))}",
        )

    update_data = body.model_dump(
        exclude_unset=True,
        include={"phone", "address", "emergency_contact_name", "emergency_contact_phone"},
    )
    for field, value in update_data.items():
        setattr(employee, field, value)

    await db.commit()
    return await _get_profile_with_relations(db, employee.id)


@router.post("/me/photo", response_model=PhotoUploadResponse)
async def upload_my_photo(
    file: UploadFile = File(...),
    employee: Employee = Depends(get_current_active_employee),
    db: AsyncSession = Depends(get_db),
) -> PhotoUploadResponse:
    raw = await file.read()
    try:
        photo_url = upload_employee_photo(employee.id, raw, file.content_type or "")
    except InvalidPhotoError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    employee.photo_url = photo_url
    await db.commit()
    return PhotoUploadResponse(photo_url=photo_url)
