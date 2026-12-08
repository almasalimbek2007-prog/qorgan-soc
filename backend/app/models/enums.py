import enum


class Severity(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"

    @property
    def rank(self) -> int:
        return ["low", "medium", "high", "critical"].index(self.value)

    @classmethod
    def max(cls, *items: "Severity") -> "Severity":
        return max(items, key=lambda s: s.rank)


class OsType(str, enum.Enum):
    windows = "windows"
    linux = "linux"
    other = "other"


class EventType(str, enum.Enum):
    login_success = "login_success"
    login_failure = "login_failure"
    logout = "logout"
    privileged_logon = "privileged_logon"
    sudo_command = "sudo_command"
    account_created = "account_created"
    account_deleted = "account_deleted"
    account_locked = "account_locked"
    group_membership_change = "group_membership_change"
    log_cleared = "log_cleared"
    process_created = "process_created"
    service_installed = "service_installed"
    other = "other"


class AlertStatus(str, enum.Enum):
    new = "new"
    acknowledged = "acknowledged"
    in_progress = "in_progress"
    resolved = "resolved"
    false_positive = "false_positive"


CLOSED_ALERT_STATUSES = (AlertStatus.resolved, AlertStatus.false_positive)


class IncidentStatus(str, enum.Enum):
    open = "open"
    investigating = "investigating"
    contained = "contained"
    resolved = "resolved"
    closed = "closed"
