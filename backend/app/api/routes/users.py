from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from pydantic import BaseModel
from sqlalchemy import select

from app.api.deps import require_admin, require_viewer
from app.models.user import UserRole
from app.services.audit_service import audit
from app.db.session import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserOut, UserUpdate
from app.services import user_service

router = APIRouter(prefix="/users", tags=["users"])


class UserBrief(BaseModel):
    id: int
    username: str
    full_name: str | None


@router.get("/assignable", response_model=list[UserBrief], dependencies=[Depends(require_viewer)])
def assignable_users(db: Session = Depends(get_db)):
    """Minimal user list (no emails) so analysts can assign alerts/incidents."""
    rows = db.scalars(select(User).where(User.is_active, User.role != UserRole.viewer).order_by(User.username))
    return [UserBrief(id=u.id, username=u.username, full_name=u.full_name) for u in rows]


@router.get("", response_model=list[UserOut], dependencies=[Depends(require_admin)])
def list_users(db: Session = Depends(get_db)) -> list[User]:
    return user_service.list_users(db)


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(body: UserCreate, db: Session = Depends(get_db), admin: User = Depends(require_admin)) -> User:
    try:
        user = user_service.create_user(db, body)
        audit(db, admin, "user.create", f"user:{user.id}", {"role": user.role.value})
        db.commit()
        return user
    except user_service.UserAlreadyExistsError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Username or email already exists") from None


@router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    body: UserUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    if user.id == admin.id and (body.is_active is False or (body.role and body.role != admin.role)):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Admins cannot demote or disable themselves")
    audit(db, admin, "user.update", f"user:{user.id}",
          {k: ("***" if k == "password" else str(v)) for k, v in body.model_dump(exclude_unset=True).items()})
    return user_service.update_user(db, user, body)
