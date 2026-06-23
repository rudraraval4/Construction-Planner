"""Password hashing and JWT access/refresh token helpers.

Two token types:
- access  — short-lived, stateless, identifies the user on each request.
- refresh — long-lived, carries a `jti` tracked in the DB so it can be revoked
            (logout) and rotated on each use.
"""

import uuid
from datetime import UTC, datetime, timedelta

from jose import jwt
from passlib.context import CryptContext

from app.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

ACCESS_TOKEN_TYPE = "access"
REFRESH_TOKEN_TYPE = "refresh"


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def _encode(payload: dict) -> str:
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def create_access_token(subject: str | int) -> str:
    expire = datetime.now(UTC) + timedelta(minutes=settings.access_token_expire_minutes)
    return _encode({"sub": str(subject), "exp": expire, "type": ACCESS_TOKEN_TYPE})


def create_refresh_token(subject: str | int) -> tuple[str, str, datetime]:
    """Return (token, jti, expires_at). The jti is persisted for revocation."""
    jti = uuid.uuid4().hex
    expires_at = datetime.now(UTC) + timedelta(days=settings.refresh_token_expire_days)
    token = _encode(
        {"sub": str(subject), "exp": expires_at, "type": REFRESH_TOKEN_TYPE, "jti": jti}
    )
    return token, jti, expires_at


def decode_token(token: str) -> dict:
    """Decode and verify signature/expiry. Raises jose.JWTError on failure."""
    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
