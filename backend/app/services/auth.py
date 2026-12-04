"""Registration, login, sessions and password reset."""

import uuid
from datetime import UTC, datetime, timedelta

from fastapi import Response
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError, Conflict, Unauthorized
from app.core.security import hash_password, hash_token, new_token, verify_password
from app.models import PasswordResetToken, User, UserSession
from app.services import audit, email


def register(db: Session, *, email_addr: str, password: str, full_name: str, locale: str, ip: str | None) -> User:
    user = User(email=email_addr.lower(), password_hash=hash_password(password), full_name=full_name, preferred_locale=locale)
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise Conflict("An account with this email already exists.", code="email_taken") from None
    audit.record(db, "user.register", user_id=user.id, ip=ip)
    return user


def authenticate(db: Session, *, email_addr: str, password: str, ip: str | None) -> User:
    user = db.scalar(select(User).where(User.email == email_addr.lower()))
    # verify_password runs a full hash even when the user does not exist.
    if not verify_password(user.password_hash if user else None, password) or user is None or not user.is_active:
        audit.record(db, "user.login_failed", user_id=user.id if user else None, ip=ip)
        db.commit()
        raise Unauthorized("Email or password is incorrect.", code="invalid_credentials")
    audit.record(db, "user.login", user_id=user.id, ip=ip)
    return user


def start_session(db: Session, user: User, response: Response, user_agent: str | None) -> None:
    settings = get_settings()
    token = new_token()
    db.add(
        UserSession(
            user_id=user.id,
            token_hash=hash_token(token),
            expires_at=datetime.now(UTC) + timedelta(hours=settings.session_ttl_hours),
            user_agent=(user_agent or "")[:255] or None,
        )
    )
    response.set_cookie(
        settings.session_cookie_name,
        token,
        max_age=settings.session_ttl_hours * 3600,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(settings.session_cookie_name, path="/", secure=settings.cookie_secure, httponly=True, samesite="lax")


def revoke_all_sessions(db: Session, user_id: uuid.UUID, except_session: uuid.UUID | None = None) -> None:
    stmt = (
        update(UserSession)
        .where(UserSession.user_id == user_id, UserSession.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )
    if except_session:
        stmt = stmt.where(UserSession.id != except_session)
    db.execute(stmt)


def request_password_reset(db: Session, email_addr: str, ip: str | None) -> None:
    """Creates a reset token if the account exists. Always behaves the same
    for unknown emails so the endpoint cannot be used to discover accounts."""
    settings = get_settings()
    user = db.scalar(select(User).where(User.email == email_addr.lower(), User.is_active.is_(True)))
    if user is None:
        return
    token = new_token()
    db.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=hash_token(token),
            expires_at=datetime.now(UTC) + timedelta(minutes=settings.password_reset_ttl_minutes),
        )
    )
    audit.record(db, "user.password_reset_requested", user_id=user.id, ip=ip)
    db.commit()
    email.send_password_reset(user.email, f"{settings.frontend_base_url}/reset-password?token={token}")


def confirm_password_reset(db: Session, token: str, new_password: str, ip: str | None) -> None:
    now = datetime.now(UTC)
    row = db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == hash_token(token)))
    if row is None or row.used_at is not None or row.expires_at <= now:
        raise AppError("This reset link is invalid or has expired.", code="reset_token_invalid")
    user = db.get(User, row.user_id)
    row.used_at = now
    user.password_hash = hash_password(new_password)
    revoke_all_sessions(db, user.id)
    audit.record(db, "user.password_reset", user_id=user.id, ip=ip)
