import json
from datetime import datetime, timezone
from ipaddress import IPv4Address, IPv6Address
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import EventType, OsType, Severity

MAX_BATCH = 1000
MAX_RAW_BYTES = 64 * 1024


def _check_raw_size(v: dict[str, Any] | None) -> dict[str, Any] | None:
    if v is not None and len(json.dumps(v, default=str)) > MAX_RAW_BYTES:
        raise ValueError(f"raw payload larger than {MAX_RAW_BYTES} bytes")
    return v


class EventIn(BaseModel):
    """Generic, already-normalized event (e.g. from a custom collector)."""

    model_config = ConfigDict(extra="forbid")

    timestamp: datetime
    host: str = Field(min_length=1, max_length=255)
    os_type: OsType
    source: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_.:\-]+$")
    event_type: EventType
    message: str = Field(default="", max_length=4000)
    username: str | None = Field(default=None, max_length=128)
    src_ip: IPv4Address | IPv6Address | None = None
    severity: Severity | None = None
    event_code: str | None = Field(default=None, max_length=32)
    external_id: str | None = Field(default=None, max_length=128)
    raw: dict[str, Any] | None = None

    @field_validator("timestamp")
    @classmethod
    def _tz(cls, v: datetime) -> datetime:
        return v if v.tzinfo else v.replace(tzinfo=timezone.utc)

    @field_validator("raw")
    @classmethod
    def _raw(cls, v: dict[str, Any] | None) -> dict[str, Any] | None:
        return _check_raw_size(v)


class LinuxLogBatch(BaseModel):
    host: str = Field(min_length=1, max_length=255, description="Used when a line has no hostname")
    lines: list[str] = Field(min_length=1, max_length=MAX_BATCH)

    @field_validator("lines")
    @classmethod
    def _line_len(cls, v: list[str]) -> list[str]:
        if any(len(line) > 8192 for line in v):
            raise ValueError("log line longer than 8192 characters")
        return v


class WindowsEventBatch(BaseModel):
    events: list[dict[str, Any]] = Field(min_length=1, max_length=MAX_BATCH)

    @field_validator("events")
    @classmethod
    def _size(cls, v: list[dict[str, Any]]) -> list[dict[str, Any]]:
        for e in v:
            _check_raw_size(e)
        return v


class IngestResult(BaseModel):
    received: int
    stored: int
    duplicates: int
    unparsed: int
    alerts_created: int


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    timestamp: datetime
    received_at: datetime
    host: str
    os_type: OsType
    source: str
    event_type: EventType
    severity: Severity
    username: str | None
    src_ip: str | None
    event_code: str | None
    wazuh_rule_level: int | None
    message: str

    @field_validator("src_ip", mode="before")
    @classmethod
    def _ip(cls, v: Any) -> str | None:
        return str(v) if v is not None else None


class EventDetail(EventOut):
    raw: dict[str, Any] | None
