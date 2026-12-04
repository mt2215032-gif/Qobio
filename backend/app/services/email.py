"""Outgoing email.

Only a development "console" backend exists in this version: it logs the
message so password reset can be exercised locally. Production runs with
EMAIL_BACKEND=disabled (enforced by Settings) until a real provider is
integrated, and the frontend hides "forgot password" in that case.
"""

import logging

from app.core.config import get_settings
from app.core.errors import ServiceUnavailable
from app.core.logging import log_event

logger = logging.getLogger("qubico.email")


def send_password_reset(email: str, link: str) -> None:
    settings = get_settings()
    if settings.email_backend == "console":
        # Development only: the reset link is written to the local log.
        log_event(logger, "DEV EMAIL (not sent): password reset link", to=email, link=link)
        return
    raise ServiceUnavailable("Password reset by email is not configured.", code="email_not_configured")
