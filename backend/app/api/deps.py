from collections.abc import Callable

import jwt
import hmac

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.user import User, UserRole

bearer = HTTPBearer(auto_error=False)

_CREDENTIALS_ERROR = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Could not validate credentials",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if creds is None:
        raise _CREDENTIALS_ERROR
    try:
        payload = decode_access_token(creds.credentials)
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, ValueError, KeyError):
        raise _CREDENTIALS_ERROR from None
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise _CREDENTIALS_ERROR
    return user


def require_roles(*roles: UserRole) -> Callable[[User], User]:
    """Dependency factory: allow only users having one of `roles`."""

    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient permissions")
        return user

    return checker


# Convenience guards
require_admin = require_roles(UserRole.admin)
require_analyst = require_roles(UserRole.admin, UserRole.analyst)
require_viewer = require_roles(UserRole.admin, UserRole.analyst, UserRole.viewer)


def require_ingest_auth(
    x_api_key: str | None = Header(default=None),
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User | None:
    """Collectors use X-API-Key; analysts/admins may also ingest with their JWT."""
    key = get_settings().ingest_api_key
    if x_api_key is not None:
        if key and hmac.compare_digest(x_api_key.encode(), key.encode()):
            return None
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid API key")
    user = get_current_user(creds, db)
    if user.role not in (UserRole.admin, UserRole.analyst):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient permissions")
    return user
