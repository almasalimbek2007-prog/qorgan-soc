"""Wazuh alert (alerts.json / integration payload) normalization."""
from datetime import datetime, timezone
from typing import Any

from app.models.enums import EventType, OsType, Severity
from app.parsers.common import NormalizedEvent, clean_ip, clean_user, parse_datetime
from app.parsers.windows import WINDOWS_EVENT_MAP


def wazuh_level_to_severity(level: int) -> Severity:
    """Wazuh rule levels 0-15 mapped to the platform's 4-level scale."""
    if level >= 12:
        return Severity.critical
    if level >= 8:
        return Severity.high
    if level >= 4:
        return Severity.medium
    return Severity.low


GROUP_MAP: list[tuple[str, EventType]] = [
    ("authentication_success", EventType.login_success),
    ("authentication_failed", EventType.login_failure),
    ("authentication_failures", EventType.login_failure),
    ("invalid_login", EventType.login_failure),
    ("adduser", EventType.account_created),
    ("sudo", EventType.sudo_command),
]


def parse_wazuh_alert(alert: dict[str, Any]) -> NormalizedEvent | None:
    rule = alert.get("rule") or {}
    if not isinstance(rule, dict) or "level" not in rule:
        return None
    try:
        level = int(rule.get("level", 0))
    except (TypeError, ValueError):
        return None
    agent = alert.get("agent") or {}
    data = alert.get("data") or {}
    win = data.get("win") or {}
    win_system = win.get("system") or {}
    win_data = win.get("eventdata") or {}
    groups = [str(g) for g in rule.get("groups") or []]

    is_windows = bool(win) or "windows" in groups
    etype = EventType.other
    event_code = str(rule.get("id")) if rule.get("id") is not None else None
    if is_windows and win_system.get("eventID"):
        try:
            etype = WINDOWS_EVENT_MAP.get(int(win_system["eventID"]), (EventType.other, ""))[0]
        except (TypeError, ValueError):
            pass
    if etype == EventType.other:
        for g, t in GROUP_MAP:
            if g in groups:
                etype = t
                break

    username = clean_user(data.get("dstuser") or data.get("srcuser") or win_data.get("targetUserName")
                          or win_data.get("subjectUserName"))
    src_ip = clean_ip(data.get("srcip") or win_data.get("ipAddress"))
    host = str(agent.get("name") or alert.get("manager", {}).get("name") or "wazuh")[:255]
    ts = parse_datetime(alert.get("timestamp")) or datetime.now(timezone.utc)
    description = rule.get("description") or "Wazuh alert"

    return NormalizedEvent(
        timestamp=ts,
        host=host,
        os_type=OsType.windows if is_windows else (OsType.linux if alert.get("agent") else OsType.other),
        source="wazuh",
        event_type=etype,
        message=f"[Wazuh rule {event_code} lvl {level}] {description}"[:4000],
        username=username,
        src_ip=src_ip,
        severity=wazuh_level_to_severity(level),
        event_code=event_code,
        wazuh_rule_level=level,
        external_id=f"wazuh:{alert['id']}" if alert.get("id") else None,
        raw=alert,
    )
