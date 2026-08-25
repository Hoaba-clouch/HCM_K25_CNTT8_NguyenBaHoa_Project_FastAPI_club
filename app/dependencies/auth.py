from collections.abc import Callable

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.core.auth_exceptions import (
    InactiveAccountException,
    InvalidTokenException,
    PermissionDeniedException,
    TokenUserNotFoundException,
)
from app.db.database import get_db
from app.models.user import User, UserRole

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    payload = decode_access_token(token)
    try:
        user_id = int(payload["sub"])
    except (KeyError, TypeError, ValueError) as exc:
        raise InvalidTokenException() from exc

    user = db.get(User, user_id)
    if user is None:
        raise TokenUserNotFoundException()
    if not user.is_active:
        raise InactiveAccountException()
    return user


def require_roles(*allowed_roles: UserRole) -> Callable[..., User]:
    def role_guard(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise PermissionDeniedException()
        return current_user

    return role_guard


get_current_admin = require_roles(UserRole.ADMIN)
