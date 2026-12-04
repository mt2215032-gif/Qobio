"""Shared request dependencies: authentication, workspace authorization."""

import ipaddress
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import Forbidden, NotFound, Unauthorized
from app.core.security import hash_token
from app.database import get_db
from app.models import BusinessMembership, BusinessWorkspace, User, UserSession

# Sessions are touched at most this often to avoid a write per request.
_TOUCH_INTERVAL = timedelta(minutes=5)


@dataclass
class AuthContext:
    user: User
    session: UserSession


def client_ip(request: Request) -> str | None:
    """The peer address, or None when it is not an IP (Unix socket, test client).

    Behind a reverse proxy, run uvicorn with --proxy-headers and
    --forwarded-allow-ips so this is the real client address."""
    host = request.client.host if request.client else None
    try:
        return str(ipaddress.ip_address(host)) if host else None
    except ValueError:
        return None


def get_auth(request: Request, db: Session = Depends(get_db)) -> AuthContext:
    settings = get_settings()
    token = request.cookies.get(settings.session_cookie_name)
    if not token:
        raise Unauthorized("Sign in to continue.")
    now = datetime.now(UTC)
    row = db.execute(
        select(UserSession, User).join(User, User.id == UserSession.user_id).where(UserSession.token_hash == hash_token(token))
    ).first()
    if row is None:
        raise Unauthorized("Your session is not valid. Please sign in again.", code="session_invalid")
    session, user = row
    if session.revoked_at is not None or session.expires_at <= now or not user.is_active:
        raise Unauthorized("Your session has ended. Please sign in again.", code="session_expired")
    if now - session.last_seen_at > _TOUCH_INTERVAL:
        session.last_seen_at = now
        db.commit()
    return AuthContext(user=user, session=session)


def current_user(auth: AuthContext = Depends(get_auth)) -> User:
    return auth.user


_ROLE_RANK = {"viewer": 0, "editor": 1, "owner": 2}


def require_workspace(db: Session, user: User, workspace_id: uuid.UUID, min_role: str = "viewer") -> BusinessWorkspace:
    """Returns the workspace if `user` is a member with at least `min_role`.

    Non-members get 404 (not 403) so workspace ids cannot be probed.
    """
    row = db.execute(
        select(BusinessWorkspace, BusinessMembership.role)
        .join(BusinessMembership, BusinessMembership.workspace_id == BusinessWorkspace.id)
        .where(BusinessWorkspace.id == workspace_id, BusinessMembership.user_id == user.id)
    ).first()
    if row is None:
        raise NotFound("Workspace not found.", code="workspace_not_found")
    workspace, role = row
    if _ROLE_RANK[role] < _ROLE_RANK[min_role]:
        raise Forbidden("You do not have permission to change this workspace.")
    return workspace
