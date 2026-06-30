from pydantic import EmailStr, Field

from app.schemas.base import ORMModel
from app.schemas.employee import EmployeeRead


class LoginRequest(ORMModel):
    email: EmailStr
    password: str


class TokenResponse(ORMModel):
    access_token: str
    token_type: str = "bearer"
    employee: EmployeeRead


class RefreshResponse(ORMModel):
    access_token: str
    token_type: str = "bearer"


class ForgotPasswordRequest(ORMModel):
    email: EmailStr


class ResetPasswordRequest(ORMModel):
    token: str
    new_password: str = Field(min_length=8)


class ChangePasswordRequest(ORMModel):
    current_password: str
    new_password: str = Field(min_length=8)


class MessageResponse(ORMModel):
    message: str
