from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.security import create_access_token
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, TokenResponse
from app.models.enums import EventType, OsType
from app.parsers.common import NormalizedEvent, clean_ip
from app.schemas.user import UserOut
from app.services.audit_service import audit
from app.services.ingest_service import store_events
from app.services.auth_service import AuthenticationError, authenticate

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    ip = clean_ip(request.client.host if request.client else None)

    def record(ok: bool) -> None:
        # The platform's own logins become security events, so brute-force against the SOC is detected too.
        store_events(db, [NormalizedEvent(
            timestamp=datetime.now(timezone.utc), host="qorgan-soc", os_type=OsType.other, source="qorgan-auth",
            event_type=EventType.login_success if ok else EventType.login_failure,
            message=f"QORGAN platform login {'succeeded' if ok else 'failed'} for '{body.username[:50]}'",
            username=body.username.lower()[:50], src_ip=ip)], 1)

    try:
        user = authenticate(db, body.username, body.password)
    except AuthenticationError:
        record(False)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid username or password") from None
    record(True)
    audit(db, user, "auth.login", details={"ip": ip})
    db.commit()
    token, expires_in = create_access_token(str(user.id), user.role.value)
    return TokenResponse(access_token=token, expires_in=expires_in)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> User:
    return user
