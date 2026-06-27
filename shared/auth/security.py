from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID

import bcrypt
import jwt
from fastapi import HTTPException, status

from shared.config import settings


class AuthError(HTTPException):
    def __init__(self, detail: str, status_code: int = status.HTTP_400_BAD_REQUEST) -> None:
        super().__init__(status_code=status_code, detail=detail)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password_hash: str, password: str) -> bool:
    return bcrypt.checkpw(password.encode(), password_hash.encode())


def generate_otp_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_otp_code(code: str) -> str:
    return hashlib.sha256(code.strip().encode()).hexdigest()


def verify_otp_code(code: str, code_hash: str) -> bool:
    return hmac.compare_digest(hash_otp_code(code), code_hash)


def issue_access_token(user_id: UUID, email: str | None) -> str:
    if not settings.auth_jwt_secret:
        raise AuthError("Auth not configured", status.HTTP_503_SERVICE_UNAVAILABLE)
    now = datetime.now(tz=UTC)
    payload = {
        "sub": str(user_id),
        "email": email,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=settings.auth_jwt_ttl_seconds)).timestamp()),
    }
    return jwt.encode(payload, settings.auth_jwt_secret, algorithm="HS256")


def decode_access_token(token: str) -> tuple[UUID, str | None]:
    if not settings.auth_jwt_secret:
        raise AuthError("Auth not configured", status.HTTP_503_SERVICE_UNAVAILABLE)
    try:
        payload = jwt.decode(token, settings.auth_jwt_secret, algorithms=["HS256"])
    except jwt.PyJWTError as exc:
        raise AuthError("Invalid token", status.HTTP_401_UNAUTHORIZED) from exc
    sub = payload.get("sub")
    if not sub:
        raise AuthError("Invalid token", status.HTTP_401_UNAUTHORIZED)
    return UUID(str(sub)), payload.get("email")
