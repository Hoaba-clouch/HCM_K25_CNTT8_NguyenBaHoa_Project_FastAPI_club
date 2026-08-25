from datetime import UTC, datetime, timedelta
from typing import Any, Literal

import bcrypt
import jwt
from app.core.auth_exceptions import ExpiredTokenException, InvalidTokenException
from app.core.config import settings

TokenType = Literal["access", "refresh"]


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except (TypeError, ValueError):
        return False


def create_access_token(*, sub: str, email: str, role: str) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": sub,
        "email": email,
        "role": role,
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
    }
    return jwt.encode(
        payload,
        settings.access_token_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def create_refresh_token(*, sub: str) -> str:
    payload = {
        "sub": sub,
        "type": "refresh",
        "exp": datetime.now(UTC) + timedelta(days=settings.refresh_token_expire_days),
    }
    return jwt.encode(
        payload,
        settings.refresh_token_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def decode_token(
    token: str,
    expected_type: TokenType,
    secret_key: str,
) -> dict[str, Any]:
    credentials_error = InvalidTokenException()
    try:
        payload = jwt.decode(
            token,
            secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["sub", "type", "exp"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise ExpiredTokenException() from exc
    except jwt.InvalidTokenError as exc:
        raise credentials_error from exc

    if payload.get("type") != expected_type:
        raise credentials_error
    return payload


def decode_access_token(token: str) -> dict[str, Any]:
    return decode_token(token, "access", settings.access_token_secret_key)


def decode_refresh_token(token: str) -> dict[str, Any]:
    return decode_token(token, "refresh", settings.refresh_token_secret_key)
