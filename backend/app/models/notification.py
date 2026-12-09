from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, Enum, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.enums import Severity


class NotificationSettings(Base):
    """Single-row table (id=1). The bot TOKEN is a secret and lives only in the environment
    (TELEGRAM_BOT_TOKEN); the chat id and filters are editable by admins in the UI."""

    __tablename__ = "notification_settings"
    __table_args__ = (CheckConstraint("language IN ('kk', 'en')", name="ck_notification_language"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    telegram_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    telegram_chat_id: Mapped[str | None] = mapped_column(String(64))
    min_severity: Mapped[Severity] = mapped_column(Enum(Severity, name="severity", create_type=False),
                                                   nullable=False, default=Severity.high)
    # Message language: 'kk' or 'en'. Follows the language an admin picks in the web UI.
    language: Mapped[str] = mapped_column(String(2), nullable=False, default="kk", server_default="kk")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False,
                                                 server_default=func.now(), onupdate=func.now())
