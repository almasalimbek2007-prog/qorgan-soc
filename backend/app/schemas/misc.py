from datetime import datetime
from ipaddress import IPv4Network, IPv6Network
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.alert import AlertOut
from app.schemas.event import EventOut


class WatchlistIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    network: IPv4Network | IPv6Network = Field(description="IP or CIDR, e.g. 203.0.113.7 or 198.51.100.0/24")
    reason: str = Field(min_length=3, max_length=255)


class WatchlistOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    network: str
    reason: str
    added_by_id: int | None
    created_at: datetime

    @field_validator("network", mode="before")
    @classmethod
    def _s(cls, v: Any) -> str:
        return str(v)


class CountItem(BaseModel):
    key: str
    count: int


class TimeBucket(BaseModel):
    bucket: datetime
    count: int
    failures: int = 0


class IpInvestigation(BaseModel):
    ip: str
    version: int
    scope: str  # private / loopback / public / reserved ...
    watchlisted: bool
    watchlist_reason: str | None
    total_events: int
    first_seen: datetime | None
    last_seen: datetime | None
    login_failures: int
    login_successes: int
    risk_score: int
    risk_level: str
    targeted_users: list[CountItem]
    hosts: list[CountItem]
    event_types: list[CountItem]
    timeline: list[TimeBucket]
    alerts: list[AlertOut]
    recent_events: list[EventOut]


class DashboardSummary(BaseModel):
    hours: int
    events_total: int
    events_by_severity: dict[str, int]
    events_by_os: dict[str, int]
    login_failures: int
    login_successes: int
    open_alerts: int
    open_alerts_by_severity: dict[str, int]
    open_incidents: int
    top_source_ips: list[CountItem]
    top_targeted_users: list[CountItem]
    top_rules: list[CountItem]
    timeline: list[TimeBucket]
    latest_alerts: list[AlertOut]


class AuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int | None
    action: str
    target: str | None
    details: dict[str, Any] | None
    created_at: datetime


class SecurityReport(BaseModel):
    generated_at: datetime
    period_from: datetime
    period_to: datetime
    generated_by: str
    events_total: int
    events_by_severity: dict[str, int]
    events_by_type: dict[str, int]
    events_by_host: list[CountItem]
    alerts_total: int
    alerts_by_severity: dict[str, int]
    alerts_by_rule: list[CountItem]
    alerts_by_status: dict[str, int]
    incidents_total: int
    incidents_by_status: dict[str, int]
    top_attacker_ips: list[CountItem]
    top_targeted_users: list[CountItem]
    critical_alerts: list[AlertOut]
    recommendations: list[str]
