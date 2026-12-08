from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, Enum, Index, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import INET, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.enums import EventType, OsType, Severity


class SecurityEvent(Base):
    """A normalized security log event (from Windows, Linux, Wazuh or the platform itself)."""

    __tablename__ = "security_events"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    host: Mapped[str] = mapped_column(String(255), nullable=False)
    os_type: Mapped[OsType] = mapped_column(Enum(OsType, name="os_type"), nullable=False)
    source: Mapped[str] = mapped_column(String(64), nullable=False)
    event_type: Mapped[EventType] = mapped_column(Enum(EventType, name="event_type"), nullable=False)
    severity: Mapped[Severity] = mapped_column(Enum(Severity, name="severity"), nullable=False)
    username: Mapped[str | None] = mapped_column(String(128))
    src_ip: Mapped[str | None] = mapped_column(INET)
    event_code: Mapped[str | None] = mapped_column(String(32))  # Windows EventID / Wazuh rule id
    wazuh_rule_level: Mapped[int | None] = mapped_column(Integer)
    message: Mapped[str] = mapped_column(Text, nullable=False, default="")
    raw: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    external_id: Mapped[str | None] = mapped_column(String(128), unique=True)

    __table_args__ = (
        Index("ix_events_timestamp", "timestamp"),
        Index("ix_events_src_ip", "src_ip"),
        Index("ix_events_type_ts", "event_type", "timestamp"),
        Index("ix_events_host", "host"),
        Index("ix_events_username", "username"),
    )
