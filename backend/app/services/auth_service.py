"""Authentication logic with account lockout (defence against password guessing)."""
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import verify_password
from app.models.user import User

log = logging.getLogger("qorgan.auth")


class AuthenticationError(Exception):
    """Raised for any failed login. Message is intentionally generic."""


def authenticate(db: Session, username: str, password: str) -> User:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    user = db.scalar(select(User).where(User.username == username.lower()))

    if user is None:
        verify_password(password, None)  # equalise timing, avoids username enumeration
        log.warning("login failed: unknown user %r", username)
        raise AuthenticationError

    if user.locked_until and user.locked_until > now:
        log.warning("login blocked: user %r locked until %s", user.username, user.locked_until)
        raise AuthenticationError

    if not verify_password(password, user.password_hash) or not user.is_active:
        user.failed_login_count += 1
        if user.failed_login_count >= settings.max_failed_logins:
            user.locked_until = now + timedelta(minutes=settings.lockout_minutes)
            user.failed_login_count = 0
            log.warning("user %r locked after repeated failures", user.username)
        db.commit()
        raise AuthenticationError

    user.failed_login_count = 0
    user.locked_until = None
    user.last_login_at = now
    db.commit()
    return user
