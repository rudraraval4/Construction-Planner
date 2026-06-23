from fastapi import Depends, Request
from jose import JWTError
from sqlalchemy.orm import Session

from app.core.cookies import ACCESS_COOKIE
from app.core.errors import AppError
from app.core.security import ACCESS_TOKEN_TYPE, decode_token
from app.database import get_db
from app.models import User


class AuthError(AppError):
    status_code = 401
    code = "unauthorized"


def _extract_access_token(request: Request) -> str | None:
    """Prefer the httpOnly cookie; fall back to a Bearer header for API clients."""
    token = request.cookies.get(ACCESS_COOKIE)
    if token:
        return token
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        return auth[7:]
    return None


class ForbiddenError(AppError):
    status_code = 403
    code = "forbidden"


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
) -> User:
    credentials_exc = AuthError("Invalid authentication credentials")

    token = _extract_access_token(request)
    if not token:
        raise credentials_exc

    try:
        payload = decode_token(token)
        if payload.get("type") != ACCESS_TOKEN_TYPE:
            raise credentials_exc
        user_id = int(payload.get("sub", 0))
    except (JWTError, ValueError) as err:
        raise credentials_exc from err

    user = db.get(User, user_id)
    if user is None:
        raise credentials_exc
    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Allow only admin users. 403 otherwise."""
    if not current_user.is_admin:
        raise ForbiddenError("Admin privileges required")
    return current_user
