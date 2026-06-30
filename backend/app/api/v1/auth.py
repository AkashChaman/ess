import datetime

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_employee, get_employee_by_email
from app.core.config import settings
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_password_reset_token,
    hash_password,
    hash_reset_token,
    verify_password,
)
from app.core.time import utcnow
from app.models.employee import Employee
from app.models.enums import EmployeeStatus
from app.schemas.auth import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    RefreshResponse,
    ResetPasswordRequest,
    TokenResponse,
)
from app.services.email import send_password_reset_email

router = APIRouter(prefix="/auth", tags=["auth"])

REFRESH_COOKIE_NAME = "refresh_token"
REFRESH_COOKIE_PATH = "/api/v1/auth"

_GENERIC_LOGIN_ERROR = "Invalid email or password"


def _set_refresh_cookie(response: Response, refresh_token: str) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path=REFRESH_COOKIE_PATH,
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
    )


async def _get_employee_by_reset_token_hash(db: AsyncSession, hashed_token: str) -> Employee | None:
    result = await db.execute(select(Employee).where(Employee.password_reset_token == hashed_token))
    return result.scalar_one_or_none()


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, response: Response, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    employee = await get_employee_by_email(db, body.email)
    if employee is None or employee.status != EmployeeStatus.ACTIVE:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, _GENERIC_LOGIN_ERROR)

    now = utcnow()
    if employee.locked_until is not None and employee.locked_until > now:
        raise HTTPException(status.HTTP_423_LOCKED, "Account temporarily locked due to repeated failed logins")

    if not verify_password(body.password, employee.password_hash):
        employee.failed_login_attempts += 1
        if employee.failed_login_attempts >= settings.failed_login_lockout_threshold:
            employee.locked_until = now + datetime.timedelta(minutes=settings.failed_login_lockout_minutes)
            employee.failed_login_attempts = 0
        await db.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, _GENERIC_LOGIN_ERROR)

    employee.failed_login_attempts = 0
    employee.locked_until = None
    await db.commit()
    await db.refresh(employee)

    access_token = create_access_token(employee.id, employee.role.value)
    refresh_token = create_refresh_token(employee.id, employee.role.value)
    _set_refresh_cookie(response, refresh_token)

    return TokenResponse(access_token=access_token, employee=employee)


@router.post("/refresh", response_model=RefreshResponse)
async def refresh(
    response: Response,
    db: AsyncSession = Depends(get_db),
    refresh_token: str | None = Cookie(default=None, alias=REFRESH_COOKIE_NAME),
) -> RefreshResponse:
    if refresh_token is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing refresh token")
    try:
        payload = decode_token(refresh_token, "refresh")
    except ValueError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired refresh token") from exc

    employee = await db.get(Employee, payload["sub"])
    if employee is None or employee.status != EmployeeStatus.ACTIVE:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired refresh token")

    new_access_token = create_access_token(employee.id, employee.role.value)
    new_refresh_token = create_refresh_token(employee.id, employee.role.value)
    _set_refresh_cookie(response, new_refresh_token)

    return RefreshResponse(access_token=new_access_token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(response: Response) -> None:
    response.delete_cookie(key=REFRESH_COOKIE_NAME, path=REFRESH_COOKIE_PATH)


@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(body: ForgotPasswordRequest, db: AsyncSession = Depends(get_db)) -> MessageResponse:
    # Always returns the same generic message regardless of whether the email
    # is registered, so this endpoint can't be used to enumerate accounts.
    generic_response = MessageResponse(message="If that email is registered, a reset link has been sent.")

    employee = await get_employee_by_email(db, body.email)
    if employee is None:
        return generic_response

    raw_token, hashed_token = generate_password_reset_token()
    employee.password_reset_token = hashed_token
    employee.password_reset_expires = utcnow() + datetime.timedelta(
        minutes=settings.password_reset_token_expire_minutes
    )
    await db.commit()

    await send_password_reset_email(employee.email, raw_token)
    return generic_response


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(body: ResetPasswordRequest, db: AsyncSession = Depends(get_db)) -> MessageResponse:
    hashed_token = hash_reset_token(body.token)
    employee = await _get_employee_by_reset_token_hash(db, hashed_token)
    now = utcnow()
    if employee is None or employee.password_reset_expires is None or employee.password_reset_expires < now:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid or expired reset token")

    employee.password_hash = hash_password(body.new_password)
    employee.password_reset_token = None
    employee.password_reset_expires = None
    employee.must_change_password = False
    employee.failed_login_attempts = 0
    employee.locked_until = None
    await db.commit()

    return MessageResponse(message="Password has been reset. You can now log in.")


@router.post("/change-password", response_model=MessageResponse)
async def change_password(
    body: ChangePasswordRequest,
    db: AsyncSession = Depends(get_db),
    employee: Employee = Depends(get_current_employee),
) -> MessageResponse:
    if not verify_password(body.current_password, employee.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Current password is incorrect")

    employee.password_hash = hash_password(body.new_password)
    employee.must_change_password = False
    await db.commit()

    return MessageResponse(message="Password changed successfully.")
