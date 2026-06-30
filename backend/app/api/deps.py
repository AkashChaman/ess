from collections.abc import Awaitable, Callable

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import decode_token
from app.models.employee import Employee
from app.models.enums import EmployeeStatus, Role

_bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_employee(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> Employee:
    """Decodes the access token and loads the Employee. 401 on any failure —
    missing/invalid/expired token, unknown employee, or deactivated account
    (defense in depth in case a token was issued before deactivation)."""
    if credentials is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
    try:
        payload = decode_token(credentials.credentials, "access")
    except ValueError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token") from exc

    employee = await db.get(Employee, payload["sub"])
    if employee is None or employee.status != EmployeeStatus.ACTIVE:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")
    return employee


async def get_current_active_employee(
    employee: Employee = Depends(get_current_employee),
) -> Employee:
    """Same as get_current_employee, plus AUTH-05: blocks all non-auth API
    calls until a must-change-password account has changed its password.
    Use this (not get_current_employee directly) as the auth dependency for
    every business-logic route added from Phase 2 onward; only the auth
    router itself (login/change-password) should depend on the bare
    get_current_employee, since change-password is how a user clears this
    flag in the first place."""
    if employee.must_change_password:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Password change required before continuing",
        )
    return employee


def require_role(*roles: Role) -> Callable[[Employee], Awaitable[Employee]]:
    async def _check(employee: Employee = Depends(get_current_active_employee)) -> Employee:
        if employee.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient permissions")
        return employee

    return _check


async def get_employee_by_email(db: AsyncSession, email: str) -> Employee | None:
    result = await db.execute(select(Employee).where(Employee.email == email))
    return result.scalar_one_or_none()
