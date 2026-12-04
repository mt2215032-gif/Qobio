"""Authentication endpoints.

Sessions are opaque random tokens in an httpOnly, SameSite=Lax cookie; only
their SHA-256 hash is stored. State-changing requests must also carry the
CSRF header (see app/main.py: csrf_middleware).
"""

import secrets

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import AuthContext, client_ip, get_auth
from app.core.config import get_settings
from app.core.errors import ServiceUnavailable
from app.core.ratelimit import rate_limiter
from app.database import get_db
from app.schemas.auth import (
    AuthConfigOut,
    LoginIn,
    PasswordResetConfirmIn,
    PasswordResetRequestIn,
    RegisterIn,
    UserOut,
)
from app.services import audit
from app.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


def _limit(request: Request, bucket: str) -> None:
    rate_limiter.check(f"{bucket}:{client_ip(request)}", get_settings().rate_limit_auth_per_minute)


@router.get(
    "/csrf",
    summary="Issue a CSRF token cookie",
    description="Sets the `qubico_csrf` cookie and returns its value. Send it back in the "
    "`X-CSRF-Token` header on every POST/PUT/PATCH/DELETE.",
)
def issue_csrf(request: Request, response: Response) -> dict[str, str]:
    settings = get_settings()
    token = request.cookies.get(settings.csrf_cookie_name) or secrets.token_urlsafe(24)
    response.set_cookie(
        settings.csrf_cookie_name,
        token,
        httponly=False,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
        max_age=60 * 60 * 24 * 30,
    )
    return {"csrf_token": token}


@router.get("/config", response_model=AuthConfigOut)
def auth_config() -> AuthConfigOut:
    return AuthConfigOut(password_reset_enabled=get_settings().password_reset_enabled)


@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "Email already registered (`email_taken`)"}, 429: {"description": "Rate limited"}},
)
def register(body: RegisterIn, request: Request, response: Response, db: Session = Depends(get_db)) -> UserOut:
    _limit(request, "register")
    user = auth_service.register(
        db,
        email_addr=body.email,
        password=body.password,
        full_name=body.full_name,
        locale=body.preferred_locale,
        ip=client_ip(request),
    )
    auth_service.start_session(db, user, response, request.headers.get("user-agent"))
    db.commit()
    return UserOut.model_validate(user)


@router.post("/login", response_model=UserOut, responses={401: {"description": "Invalid credentials (`invalid_credentials`)"}})
def login(body: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)) -> UserOut:
    _limit(request, "login")
    user = auth_service.authenticate(db, email_addr=body.email, password=body.password, ip=client_ip(request))
    auth_service.start_session(db, user, response, request.headers.get("user-agent"))
    db.commit()
    return UserOut.model_validate(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response, auth: AuthContext = Depends(get_auth), db: Session = Depends(get_db)) -> Response:
    from datetime import UTC, datetime

    auth.session.revoked_at = datetime.now(UTC)
    db.add(auth.session)
    audit.record(db, "user.logout", user_id=auth.user.id)
    db.commit()
    response.status_code = status.HTTP_204_NO_CONTENT
    auth_service.clear_session_cookie(response)
    return response


@router.post(
    "/password-reset/request",
    status_code=status.HTTP_202_ACCEPTED,
    description="Always returns 202, whether or not the email has an account.",
)
def password_reset_request(body: PasswordResetRequestIn, request: Request, db: Session = Depends(get_db)) -> dict:
    if not get_settings().password_reset_enabled:
        raise ServiceUnavailable("Password reset is not available.", code="password_reset_disabled")
    _limit(request, "reset")
    auth_service.request_password_reset(db, body.email, client_ip(request))
    return {"status": "accepted"}


@router.post("/password-reset/confirm", status_code=status.HTTP_204_NO_CONTENT)
def password_reset_confirm(body: PasswordResetConfirmIn, request: Request, db: Session = Depends(get_db)) -> Response:
    _limit(request, "reset")
    auth_service.confirm_password_reset(db, body.token, body.new_password, client_ip(request))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
