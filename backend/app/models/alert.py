from datetime import datetime

from sqlalchemy import (Column, DateTime, Enum, ForeignKey, Index, Integer, String, Table,
                        Text, func)
from sqlalchemy.dialects.postgresql import INET
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import AlertStatus, Severity
from app.models.event import SecurityEvent

alert_events = Table(
    "alert_events",
    Base.metadata,
    Column("alert_id", ForeignKey("alerts.id", ondelete="CASCADE"), primary_key=True),
    Column("event_id", ForeignKey("security_events.id", ondelete="CASCADE"), primary_key=True),
)


class Alert(Base):
    """Result of a detection rule firing; may aggregate many events."""

    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    rule: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    mitre_technique: Mapped[str | None] = mapped_column(String(32))
    severity: Mapped[Severity] = mapped_column(Enum(Severity, name="severity"), nullable=False)
    status: Mapped[AlertStatus] = mapped_column(
        Enum(AlertStatus, name="alert_status"), nullable=False, default=AlertStatus.new
    )
    dedup_key: Mapped[str] = mapped_column(String(255), nullable=False)
    src_ip: Mapped[str | None] = mapped_column(INET)
    username: Mapped[str | None] = mapped_column(String(128))
    host: Mapped[str | None] = mapped_column(String(255))
    event_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    first_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    assignee_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    incident_id: Mapped[int | None] = mapped_column(ForeignKey("incidents.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    events: Mapped[list[SecurityEvent]] = relationship(secondary=alert_events, order_by=SecurityEvent.timestamp)

    __table_args__ = (
        Index("ix_alerts_rule_key", "rule", "dedup_key"),
        Index("ix_alerts_status_sev", "status", "severity"),
        Index("ix_alerts_last_seen", "last_seen"),
    )


