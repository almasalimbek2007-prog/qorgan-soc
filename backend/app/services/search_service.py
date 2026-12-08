"""Event & alert search with validated filters (all values bound as SQL parameters)."""
from dataclasses import dataclass
from datetime import datetime
from ipaddress import IPv4Network, IPv6Network

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session

from app.models.alert import Alert
from app.models.enums import AlertStatus, EventType, OsType, Severity
from app.models.event import SecurityEvent


def _escape_like(s: str) -> str:
    return s.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


@dataclass
class EventFilter:
    q: str | None = None
    host: str | None = None
    username: str | None = None
    source: str | None = None
    src_ip: IPv4Network | IPv6Network | None = None  # single IP is a /32 network
    os_type: list[OsType] | None = None
    event_type: list[EventType] | None = None
    severity: list[Severity] | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None


def apply_event_filter(stmt: Select, f: EventFilter) -> Select:
    E = SecurityEvent
    if f.q:
        pat = f"%{_escape_like(f.q)}%"
        stmt = stmt.where(or_(E.message.ilike(pat, escape="\\"), E.username.ilike(pat, escape="\\"),
                              E.host.ilike(pat, escape="\\")))
    if f.host:
        stmt = stmt.where(E.host == f.host)
    if f.username:
        stmt = stmt.where(E.username == f.username)
    if f.source:
        stmt = stmt.where(E.source == f.source)
    if f.src_ip is not None:
        stmt = stmt.where(E.src_ip.op("<<=")(str(f.src_ip)))
    if f.os_type:
        stmt = stmt.where(E.os_type.in_(f.os_type))
    if f.event_type:
        stmt = stmt.where(E.event_type.in_(f.event_type))
    if f.severity:
        stmt = stmt.where(E.severity.in_(f.severity))
    if f.date_from:
        stmt = stmt.where(E.timestamp >= f.date_from)
    if f.date_to:
        stmt = stmt.where(E.timestamp <= f.date_to)
    return stmt


def search_events(db: Session, f: EventFilter, limit: int, offset: int, sort_desc: bool = True
                  ) -> tuple[list[SecurityEvent], int]:
    base = apply_event_filter(select(SecurityEvent), f)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    order = SecurityEvent.timestamp.desc() if sort_desc else SecurityEvent.timestamp.asc()
    items = list(db.scalars(base.order_by(order, SecurityEvent.id.desc()).limit(limit).offset(offset)))
    return items, total


@dataclass
class AlertFilter:
    q: str | None = None
    status: list[AlertStatus] | None = None
    severity: list[Severity] | None = None
    rule: str | None = None
    src_ip: IPv4Network | IPv6Network | None = None
    host: str | None = None
    assignee_id: int | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None


def search_alerts(db: Session, f: AlertFilter, limit: int, offset: int) -> tuple[list[Alert], int]:
    stmt = select(Alert)
    if f.q:
        pat = f"%{_escape_like(f.q)}%"
        stmt = stmt.where(or_(Alert.title.ilike(pat, escape="\\"), Alert.description.ilike(pat, escape="\\")))
    if f.status:
        stmt = stmt.where(Alert.status.in_(f.status))
    if f.severity:
        stmt = stmt.where(Alert.severity.in_(f.severity))
    if f.rule:
        stmt = stmt.where(Alert.rule == f.rule)
    if f.src_ip is not None:
        stmt = stmt.where(Alert.src_ip.op("<<=")(str(f.src_ip)))
    if f.host:
        stmt = stmt.where(Alert.host == f.host)
    if f.assignee_id:
        stmt = stmt.where(Alert.assignee_id == f.assignee_id)
    if f.date_from:
        stmt = stmt.where(Alert.last_seen >= f.date_from)
    if f.date_to:
        stmt = stmt.where(Alert.first_seen <= f.date_to)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = list(db.scalars(stmt.order_by(Alert.last_seen.desc(), Alert.id.desc()).limit(limit).offset(offset)))
    return items, total
