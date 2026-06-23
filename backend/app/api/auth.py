from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Request, Response, status
from jose import JWTError
from sqlalchemy.orm import Session

from app.core.cookies import (
    REFRESH_COOKIE,
    clear_auth_cookies,
    generate_csrf_token,
    set_auth_cookies,
)
from app.core.errors import AppError
from app.core.ratelimit import limiter
from app.core.security import (
    REFRESH_TOKEN_TYPE,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.database import get_db
from app.dependencies import get_current_user
from app.models import RefreshToken, User
from app.schemas.user import UserCreate, UserLogin, UserOut

router = APIRouter()


class AuthError(AppError):
    status_code = status.HTTP_401_UNAUTHORIZED
    code = "unauthorized"


def _issue_session(db: Session, user: User, response: Response) -> None:
    """Mint access + refresh tokens, persist the refresh jti, and set cookies."""
    access = create_access_token(user.id)
    refresh, jti, expires_at = create_refresh_token(user.id)
    db.add(RefreshToken(jti=jti, user_id=user.id, expires_at=expires_at))
    db.commit()
    set_auth_cookies(response, access, refresh, generate_csrf_token())


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
@limiter.limit("10/hour")
def register(
    request: Request,
    payload: UserCreate,
    response: Response,
    db: Session = Depends(get_db),
):
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise AppError(
            "Email already registered", status_code=status.HTTP_409_CONFLICT, code="conflict"
        )

    user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        name=payload.name,
        organization=payload.organization,
        phone=payload.phone,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    _issue_session(db, user, response)
    return UserOut.model_validate(user)


@router.post("/login", response_model=UserOut)
@limiter.limit("10/minute")
def login(request: Request, payload: UserLogin, response: Response, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise AuthError("Invalid email or password")

    _issue_session(db, user, response)
    return UserOut.model_validate(user)


@router.post("/refresh", response_model=UserOut)
def refresh(request: Request, response: Response, db: Session = Depends(get_db)):
    """Rotate the refresh token: validate, revoke the old, issue a fresh pair."""
    token = request.cookies.get(REFRESH_COOKIE)
    if not token:
        raise AuthError("No refresh token")

    try:
        payload = decode_token(token)
        if payload.get("type") != REFRESH_TOKEN_TYPE:
            raise AuthError("Invalid refresh token")
        jti = payload.get("jti")
        user_id = int(payload.get("sub", 0))
    except (JWTError, ValueError) as err:
        raise AuthError("Invalid refresh token") from err

    record = db.query(RefreshToken).filter(RefreshToken.jti == jti).first()
    now = datetime.now(UTC)
    if (
        record is None
        or record.revoked
        or record.user_id != user_id
        or record.expires_at.replace(tzinfo=UTC) < now
    ):
        raise AuthError("Refresh token expired or revoked")

    user = db.get(User, user_id)
    if user is None:
        raise AuthError("User no longer exists")

    record.revoked = True  # rotation: this token can't be reused
    db.commit()

    _issue_session(db, user, response)
    return UserOut.model_validate(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    """Revoke the current refresh token and clear all auth cookies."""
    token = request.cookies.get(REFRESH_COOKIE)
    if token:
        try:
            jti = decode_token(token).get("jti")
            record = db.query(RefreshToken).filter(RefreshToken.jti == jti).first()
            if record and not record.revoked:
                record.revoked = True
                db.commit()
        except JWTError:
            pass  # invalid token — just clear cookies
    # Clear cookies on the injected response (FastAPI uses it for the 204).
    clear_auth_cookies(response)
    response.status_code = status.HTTP_204_NO_CONTENT
    return None


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user
