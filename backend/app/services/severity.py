"""Severity classification for individual events (alerts have their own severity per rule)."""
from app.models.enums import EventType, Severity
from app.parsers.common import NormalizedEvent

BASE_SEVERITY: dict[EventType, Severity] = {
    EventType.login_success: Severity.low,
    EventType.login_failure: Severity.low,
    EventType.logout: Severity.low,
    EventType.privileged_logon: Severity.low,
    EventType.sudo_command: Severity.low,
    EventType.process_created: Severity.low,
    EventType.other: Severity.low,
    EventType.account_created: Severity.medium,
    EventType.account_deleted: Severity.medium,
    EventType.account_locked: Severity.medium,
    EventType.service_installed: Severity.medium,
    EventType.group_membership_change: Severity.high,
    EventType.log_cleared: Severity.critical,
}

SUSPICIOUS_USERS = {"root", "administrator", "admin"}


def classify_event(ev: NormalizedEvent) -> Severity:
    """Explicit severity (e.g. from Wazuh level) wins, but never below the base for that type."""
    base = BASE_SEVERITY.get(ev.event_type, Severity.low)
    if ev.event_type == EventType.login_failure and ev.username and ev.username.lower() in SUSPICIOUS_USERS:
        base = Severity.medium
    return Severity.max(base, ev.severity) if ev.severity else base
