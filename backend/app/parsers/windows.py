"""Windows Security event log normalization.

Accepts events as JSON in either flat form
    {"EventID": 4625, "TimeCreated": "...", "Computer": "...", "TargetUserName": "...", "IpAddress": "..."}
or nested (Winlogbeat / Wazuh "win" style)
    {"System": {"EventID": 4625, "Computer": ..., "TimeCreated": {"SystemTime": ...}}, "EventData": {...}}
"""
from datetime import datetime, timezone
from typing import Any

from app.models.enums import EventType, OsType
from app.parsers.common import NormalizedEvent, clean_ip, clean_user, parse_datetime

# EventID -> (event type, human description)
WINDOWS_EVENT_MAP: dict[int, tuple[EventType, str]] = {
    4624: (EventType.login_success, "An account was successfully logged on"),
    4625: (EventType.login_failure, "An account failed to log on"),
    4634: (EventType.logout, "An account was logged off"),
    4647: (EventType.logout, "User initiated logoff"),
    4648: (EventType.login_success, "A logon was attempted using explicit credentials"),
    4672: (EventType.privileged_logon, "Special privileges assigned to new logon"),
    4688: (EventType.process_created, "A new process has been created"),
    4720: (EventType.account_created, "A user account was created"),
    4726: (EventType.account_deleted, "A user account was deleted"),
    4728: (EventType.group_membership_change, "A member was added to a security-enabled global group"),
    4732: (EventType.group_membership_change, "A member was added to a security-enabled local group"),
    4756: (EventType.group_membership_change, "A member was added to a security-enabled universal group"),
    4740: (EventType.account_locked, "A user account was locked out"),
    1102: (EventType.log_cleared, "The audit log was cleared"),
    7045: (EventType.service_installed, "A new service was installed in the system"),
}

LOGON_TYPES = {2: "Interactive", 3: "Network", 4: "Batch", 5: "Service", 7: "Unlock",
               8: "NetworkCleartext", 10: "RemoteInteractive (RDP)", 11: "CachedInteractive"}


def _ci_get(d: dict[str, Any], *keys: str) -> Any:
    """Case-insensitive dict lookup trying several key names."""
    lower = {k.lower(): v for k, v in d.items()}
    for k in keys:
        if k.lower() in lower:
            return lower[k.lower()]
    return None


def parse_windows_event(ev: dict[str, Any]) -> NormalizedEvent | None:
    system = _ci_get(ev, "System") or {}
    data = _ci_get(ev, "EventData", "eventdata") or {}
    if not isinstance(system, dict):
        system = {}
    if not isinstance(data, dict):
        data = {}
    flat = {**ev, **system, **data}

    raw_id = _ci_get(flat, "EventID", "event_id", "eventID", "id")
    if isinstance(raw_id, dict):  # {"#text": "4625"}
        raw_id = raw_id.get("#text")
    try:
        event_id = int(raw_id)
    except (TypeError, ValueError):
        return None

    tc = _ci_get(flat, "TimeCreated", "timestamp", "@timestamp", "systemTime")
    if isinstance(tc, dict):
        tc = _ci_get(tc, "SystemTime", "@SystemTime")
    ts = parse_datetime(tc) or datetime.now(timezone.utc)

    host = str(_ci_get(flat, "Computer", "computer", "hostname") or "unknown-windows-host")[:255]
    etype, desc = WINDOWS_EVENT_MAP.get(event_id, (EventType.other, f"Windows event {event_id}"))

    # For 4720/4732 the *target* is the account created/added; subject is who did it.
    username = clean_user(_ci_get(flat, "TargetUserName", "targetUserName"))
    subject = clean_user(_ci_get(flat, "SubjectUserName", "subjectUserName"))
    if etype in (EventType.process_created, EventType.log_cleared, EventType.service_installed,
                 EventType.group_membership_change) or not username:
        username = subject or username
    domain = clean_user(_ci_get(flat, "TargetDomainName", "targetDomainName"))
    src_ip = clean_ip(_ci_get(flat, "IpAddress", "ipAddress", "SourceAddress", "srcip"))
    workstation = clean_user(_ci_get(flat, "WorkstationName", "workstationName"))

    parts = [desc]
    if username:
        parts.append(f"user={domain + chr(92) if domain else ''}{username}")
    if src_ip:
        parts.append(f"src_ip={src_ip}")
    if workstation:
        parts.append(f"workstation={workstation}")
    lt = _ci_get(flat, "LogonType", "logonType")
    try:
        if lt is not None:
            parts.append(f"logon_type={LOGON_TYPES.get(int(lt), lt)}")
    except (TypeError, ValueError):
        pass
    if etype == EventType.group_membership_change:
        parts.append(f"group={_ci_get(flat, 'TargetUserName')} member={_ci_get(flat, 'MemberName')}")
    if event_id == 4688:
        proc = _ci_get(flat, "NewProcessName", "newProcessName")
        if proc:
            parts.append(f"process={proc}")
    if etype == EventType.login_failure:
        status = _ci_get(flat, "SubStatus", "subStatus", "Status")
        if status:
            parts.append(f"status={status}")

    record = _ci_get(flat, "EventRecordID", "eventRecordID")
    return NormalizedEvent(
        timestamp=ts,
        host=host,
        os_type=OsType.windows,
        source="windows-security",
        event_type=etype,
        message=" | ".join(parts),
        username=username,
        src_ip=src_ip,
        event_code=str(event_id),
        external_id=f"win:{host}:{record}" if record else None,
        raw=ev,
    )
