"""Auth cookie management: access, refresh, and CSRF cookies.

- access/refresh tokens are httpOnly (never readable by JS) — mitigates XSS theft.
- the CSRF token is a readable cookie that the SPA echoes back in a header
  (double-submit pattern), enforced by csrf middleware on state-changing requests.
"""

from __future__ import annotations

import secrets
from typing import Literal

from starlette.responses import Response

from app.config import settings

ACCESS_COOKIE = "access_token"
REFRESH_COOKIE = "refresh_token"
CSRF_COOKIE = "csrf_token"

# Refresh cookie is only sent to the auth endpoints that need it.
_REFRESH_PATH = "/auth"


def generate_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def set_auth_cookies(
    response: Response, access_token: str, refresh_token: str, csrf_token: str
) -> None:
    secure = settings.cookie_secure
    samesite: Literal["lax", "strict", "none"] = settings.cookie_samesite  # type: ignore[assignment]
    domain = settings.cookie_domain
    access_max_age = settings.access_token_expire_minutes * 60
    refresh_max_age = settings.refresh_token_expire_days * 24 * 60 * 60

    response.set_cookie(
        ACCESS_COOKIE,
        access_token,
        max_age=access_max_age,
        httponly=True,
        secure=secure,
        samesite=samesite,
        domain=domain,
        path="/",
    )
    response.set_cookie(
        REFRESH_COOKIE,
        refresh_token,
        max_age=refresh_max_age,
        httponly=True,
        secure=secure,
        samesite=samesite,
        domain=domain,
        path=_REFRESH_PATH,
    )
    # Readable by JS so the SPA can echo it back in the X-CSRF-Token header.
    response.set_cookie(
        CSRF_COOKIE,
        csrf_token,
        max_age=refresh_max_age,
        httponly=False,
        secure=secure,
        samesite=samesite,
        domain=domain,
        path="/",
    )


def clear_auth_cookies(response: Response) -> None:
    domain = settings.cookie_domain
    response.delete_cookie(ACCESS_COOKIE, path="/", domain=domain)
    response.delete_cookie(REFRESH_COOKIE, path=_REFRESH_PATH, domain=domain)
    response.delete_cookie(CSRF_COOKIE, path="/", domain=domain)
