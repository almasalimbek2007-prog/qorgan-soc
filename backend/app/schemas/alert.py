from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import AlertStatus, IncidentStatus, Severity
from app.schemas.event import EventOut


def _ip(v: Any) -> str | None:
    return str(v) if v is not None else None


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    rule: str
    title: str
    description: str
    mitre_technique: str | None
    severity: Severity
    status: AlertStatus
    src_ip: str | None
    username: str | None
    host: str | None
    event_count: int
    first_seen: datetime
    last_seen: datetime
    assignee_id: int | None
    incident_id: int | None
    created_at: datetime
    updated_at: datetime

    @field_validator("src_ip", mode="before")
    @classmethod
    def _v_ip(cls, v: Any) -> str | None:
        return _ip(v)


class AlertDetail(AlertOut):
    events: list[EventOut]


class AlertUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: AlertStatus | None = None
    assignee_id: int | None = Field(default=None, ge=1)
    severity: Severity | None = None


class AlertBulkUpdate(BaseModel):
    """Change the status of many alerts in ONE request (the UI used to send one request per alert)."""
    model_config = ConfigDict(extra="forbid")

    ids: list[int] = Field(min_length=1, max_length=500)
    status: AlertStatus


class NoteIn(BaseModel):
    body: str = Field(min_length=1, max_length=5000)


class NoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    author_id: int | None
    body: str
    created_at: datetime


class IncidentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=3, max_length=255)
    description: str = Field(default="", max_length=10000)
    severity: Severity | None = None  # default: highest severity of linked alerts
    alert_ids: list[int] = Field(default_factory=list, max_length=500)
    assignee_id: int | None = Field(default=None, ge=1)


class IncidentUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=3, max_length=255)
    description: str | None = Field(default=None, max_length=10000)
    severity: Severity | None = None
    status: IncidentStatus | None = None
    assignee_id: int | None = Field(default=None, ge=1)
    add_alert_ids: list[int] = Field(default_factory=list, max_length=500)


class IncidentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    severity: Severity
    status: IncidentStatus
    assignee_id: int | None
    created_by_id: int | None
    created_at: datetime
    updated_at: datetime
    closed_at: datetime | None
    alert_count: int = 0


class IncidentDetail(IncidentOut):
    alerts: list[AlertOut]
    notes: list[NoteOut]
