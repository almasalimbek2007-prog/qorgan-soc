import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.user import UserRole

USERNAME_RE = re.compile(r"^[a-zA-Z0-9_.-]{3,50}$")


def validate_password_strength(v: str) -> str:
    """Policy: 12+ chars, upper, lower, digit, symbol."""
    checks = [
        (len(v) >= 12, "at least 12 characters"),
        (re.search(r"[A-Z]", v), "an uppercase letter"),
        (re.search(r"[a-z]", v), "a lowercase letter"),
        (re.search(r"\d", v), "a digit"),
        (re.search(r"[^A-Za-z0-9]", v), "a special character"),
    ]
    missing = [msg for ok, msg in checks if not ok]
    if missing:
        raise ValueError("password must contain " + ", ".join(missing))
    return v


class UserBase(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    full_name: str | None = Field(default=None, max_length=120)
    role: UserRole = UserRole.viewer

    @field_validator("username")
    @classmethod
    def _username(cls, v: str) -> str:
        if not USERNAME_RE.match(v):
            raise ValueError("username may contain only letters, digits, '_', '.', '-'")
        return v.lower()


class UserCreate(UserBase):
    password: str = Field(max_length=128)

    @field_validator("password")
    @classmethod
    def _pw(cls, v: str) -> str:
        return validate_password_strength(v)


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, max_length=120)
    role: UserRole | None = None
    is_active: bool | None = None
    password: str | None = Field(default=None, max_length=128)

    @field_validator("password")
    @classmethod
    def _pw(cls, v: str | None) -> str | None:
        return validate_password_strength(v) if v is not None else v


class UserOut(BaseModel):
    """Public representation — never includes password hash."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: EmailStr
    full_name: str | None
    role: UserRole
    is_active: bool
    last_login_at: datetime | None
    created_at: datetime
