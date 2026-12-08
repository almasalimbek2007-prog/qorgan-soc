"""Shared normalized-event structure produced by every parser."""
import ipaddress
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from app.models.enums import EventType, OsType, Severity


@dataclass
class NormalizedEvent:
    timestamp: datetime
    host: str
    os_type: OsType
    source: str
    event_type: EventType
    message: str
    username: str | None = None
    src_ip: str | None = None
    severity: Severity | None = None  # None -> classified by severity module
    event_code: str | None = None
    wazuh_rule_level: int | None = None
    external_id: str | None = None
    raw: dict[str, Any] | None = field(default=None, repr=False)


def clean_ip(value: Any) -> str | None:
    """Return a valid IP string or None (handles '-', '::1', '::ffff:1.2.3.4', empty)."""
    if not value or not isinstance(value, str):
        return None
    value = value.strip()
    try:
        ip = ipaddress.ip_address(value)
    except ValueError:
        return None
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return str(ip)


def clean_user(value: Any) -> str | None:
    if not value or not isinstance(value, str):
        return None
    value = value.strip()
    if value in {"-", "", "N/A"}:
        return None
    return value[:128]


def parse_datetime(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        dt = value
    elif isinstance(value, str) and value:
        v = value.strip().replace("Z", "+00:00")
        # Wazuh uses "+0000" (no colon)
        if len(v) > 5 and v[-5] in "+-" and v[-4:].isdigit() and ":" not in v[-5:]:
            v = v[:-2] + ":" + v[-2:]
        try:
            dt = datetime.fromisoformat(v)
        except ValueError:
            return None
    else:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
