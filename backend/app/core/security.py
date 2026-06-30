import datetime
import hashlib
import secrets
from typing import Any, Literal

import bcrypt
from jose import JWTError, jwt

from app.core.config import settings

TokenType = Literal["access", "refresh"]


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode(), password_hash.encode())


def _create_token(employee_id: str, role: str, token_type: TokenType, expires_delta: datetime.timedelta) -> str:
    now = datetime.datetime.now(datetime.UTC)
    payload: dict[str, Any] = {
        "sub": employee_id,
        "role": role,
        "type": token_type,
        "iat": now,
        "exp": now + expires_delta,
        # Guarantees uniqueness even when two tokens are issued in the same
        # second (e.g. back-to-back refresh calls), and gives a hook for
        # future server-side revocation by token id if that's ever needed.
        "jti": secrets.token_urlsafe(16),
    }
    secret = settings.jwt_secret if token_type == "access" else settings.jwt_refresh_secret
    return jwt.encode(payload, secret, algorithm="HS256")


def create_access_token(employee_id: str, role: str) -> str:
    return _create_token(
        employee_id, role, "access", datetime.timedelta(minutes=settings.access_token_expire_minutes)
    )


def create_refresh_token(employee_id: str, role: str) -> str:
    return _create_token(
        employee_id, role, "refresh", datetime.timedelta(days=settings.refresh_token_expire_days)
    )


def decode_token(token: str, token_type: TokenType) -> dict[str, Any]:
    secret = settings.jwt_secret if token_type == "access" else settings.jwt_refresh_secret
    try:
        payload = jwt.decode(token, secret, algorithms=["HS256"])
    except JWTError as exc:
        raise ValueError("Invalid or expired token") from exc
    if payload.get("type") != token_type:
        raise ValueError("Unexpected token type")
    return payload


def generate_password_reset_token() -> tuple[str, str]:
    """Returns (raw_token, hashed_token). Only the hash is persisted; the raw
    token is what's emailed to the user, so a leaked DB row alone can't be
    used to reset a password."""
    raw_token = secrets.token_urlsafe(32)
    hashed_token = hash_reset_token(raw_token)
    return raw_token, hashed_token


def hash_reset_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode()).hexdigest()
