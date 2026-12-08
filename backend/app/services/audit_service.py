from typing import Any

from sqlalchemy.orm import Session

from app.models.audit import AuditLog
from app.models.user import User


def audit(db: Session, user: User | None, action: str, target: str | None = None,
          details: dict[str, Any] | None = None) -> None:
    """Adds an audit record to the session (committed together with the caller's change)."""
    db.add(AuditLog(user_id=user.id if user else None, action=action, target=target, details=details))
