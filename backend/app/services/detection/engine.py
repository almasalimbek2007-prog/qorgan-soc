"""Rule-based detection engine.

Each rule looks at a newly stored event plus recent history in PostgreSQL and either creates a
new alert or updates an open alert with the same (rule, dedup_key) — so a 500-attempt brute-force
is ONE alert with event_count=500, not 500 alerts.

Time windows are relative to the event's own timestamp, so historical logs are evaluated correctly.
"""
import ipaddress
import re
from dataclasses import dataclass
from datetime import timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import distinct, func, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.models.alert import Alert, alert_events
from app.models.enums import CLOSED_ALERT_STATUSES, EventType, Severity
from app.models.event import SecurityEvent
from app.models.watchlist import WatchlistEntry

LOGIN_TYPES = (EventType.login_success, EventType.login_failure)


@dataclass
class Finding:
    rule: str
    title: str
    description: str
    severity: Severity
    dedup_key: str
    mitre: str | None = None
    window: timedelta = timedelta(hours=1)  # how long an open alert keeps absorbing new events
    related: tuple = ()  # SQL conditions selecting earlier events to attach when the alert is created


def _count(db: Session, *where) -> int:
    return db.scalar(select(func.count()).select_from(SecurityEvent).where(*where)) or 0


INTERNAL_NETS = [ipaddress.ip_network(n) for n in
                 ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8", "fc00::/7", "fe80::/10", "::1/128")]
IP_KEYED_RULES = {"BRUTE_FORCE", "PASSWORD_SPRAY"}


SYSTEM_ACCOUNT_RE = re.compile(r"^(SYSTEM|LOCAL SERVICE|NETWORK SERVICE|ANONYMOUS LOGON|DWM-\d+|UMFD-\d+)$", re.I)


def is_system_account(username: str | None) -> bool:
    """Windows' own service/machine logons (SYSTEM, DWM-1, LAPTOP$ ...) happen all day and night."""
    return not username or bool(SYSTEM_ACCOUNT_RE.match(username)) or username.endswith("$")


def is_internal(ip: str) -> bool:
    """Corporate/lab address space (RFC 1918, loopback, ULA). Everything else is treated as external."""
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return any(addr in n for n in INTERNAL_NETS if n.version == addr.version)


def _watchlisted(db: Session, ip: str) -> WatchlistEntry | None:
    return db.scalar(select(WatchlistEntry).where(WatchlistEntry.network.op(">>=")(ip)).limit(1))


def evaluate(db: Session, ev: SecurityEvent, s: Settings) -> list[Finding]:
    out: list[Finding] = []
    ts = ev.timestamp
    ip = str(ev.src_ip) if ev.src_ip is not None else None
    bf_win = timedelta(minutes=s.brute_force_window_minutes)
    spray_win = timedelta(minutes=s.spray_window_minutes)

    if ev.event_type == EventType.login_failure and ip:
        fails = _count(db, SecurityEvent.event_type == EventType.login_failure,
                       SecurityEvent.src_ip == ip,
                       SecurityEvent.timestamp.between(ts - bf_win, ts))
        if fails >= s.brute_force_threshold:
            out.append(Finding(
                "BRUTE_FORCE", f"Brute-force attack from {ip}",
                f"{fails} failed logins from {ip} within {s.brute_force_window_minutes} min "
                f"(threshold {s.brute_force_threshold}).",
                Severity.high, ip, "T1110.001", bf_win * 6,
                (SecurityEvent.event_type == EventType.login_failure, SecurityEvent.src_ip == ip,
                 SecurityEvent.timestamp.between(ts - bf_win, ts))))

        users = db.scalar(select(func.count(distinct(SecurityEvent.username))).where(
            SecurityEvent.event_type == EventType.login_failure, SecurityEvent.src_ip == ip,
            SecurityEvent.timestamp.between(ts - spray_win, ts))) or 0
        if users >= s.spray_user_threshold:
            out.append(Finding(
                "PASSWORD_SPRAY", f"Password spraying from {ip}",
                f"{ip} failed to log in as {users} different accounts within "
                f"{s.spray_window_minutes} min.", Severity.high, ip, "T1110.003", spray_win * 6,
                (SecurityEvent.event_type == EventType.login_failure, SecurityEvent.src_ip == ip,
                 SecurityEvent.timestamp.between(ts - spray_win, ts))))

    if ev.event_type == EventType.login_failure and ev.username:
        q = select(func.count(), func.count(distinct(SecurityEvent.src_ip))).where(
            SecurityEvent.event_type == EventType.login_failure, SecurityEvent.username == ev.username,
            SecurityEvent.host == ev.host, SecurityEvent.timestamp.between(ts - spray_win, ts))
        total, ips = db.execute(q).one()
        if total >= s.account_targeted_threshold and ips >= 2:
            out.append(Finding(
                "ACCOUNT_TARGETED", f"Account '{ev.username}' targeted on {ev.host}",
                f"{total} failed logins for '{ev.username}' from {ips} different IPs within "
                f"{s.spray_window_minutes} min (distributed guessing).",
                Severity.medium, f"{ev.username}@{ev.host}", "T1110", spray_win * 6,
                (SecurityEvent.event_type == EventType.login_failure, SecurityEvent.username == ev.username,
                 SecurityEvent.host == ev.host, SecurityEvent.timestamp.between(ts - spray_win, ts))))

    if ev.event_type == EventType.login_success:
        if ip:
            prior_fails = _count(db, SecurityEvent.event_type == EventType.login_failure,
                                 SecurityEvent.src_ip == ip,
                                 SecurityEvent.timestamp.between(ts - bf_win * 2, ts))
            if prior_fails >= s.compromise_failure_threshold:
                out.append(Finding(
                    "BRUTE_FORCE_SUCCESS", f"Successful login after brute-force from {ip}",
                    f"User '{ev.username}' logged in on {ev.host} from {ip} after {prior_fails} "
                    f"failed attempts — possible account compromise.",
                    Severity.critical, f"{ip}|{ev.username}", "T1110", timedelta(hours=1),
                    (SecurityEvent.event_type == EventType.login_failure, SecurityEvent.src_ip == ip,
                     SecurityEvent.timestamp.between(ts - bf_win * 2, ts))))

        local = ts.astimezone(ZoneInfo(s.timezone))
        if s.off_hours_start <= local.hour < s.off_hours_end and not is_system_account(ev.username):
            out.append(Finding(
                "OFF_HOURS_LOGIN", f"Off-hours login by '{ev.username}'",
                f"Successful login at {local:%H:%M} ({s.timezone}) on {ev.host}"
                f"{' from ' + ip if ip else ''}.",
                Severity.medium, f"{ev.username}@{ev.host}", "T1078", timedelta(hours=8)))

        if ip and ev.username:
            history = select(SecurityEvent.id).where(
                SecurityEvent.event_type == EventType.login_success, SecurityEvent.username == ev.username,
                SecurityEvent.timestamp < ts, SecurityEvent.id != ev.id)
            has_history = db.scalar(history.limit(1)) is not None
            seen_ip = db.scalar(history.where(SecurityEvent.src_ip == ip).limit(1)) is not None
            if has_history and not seen_ip and not is_internal(ip):
                out.append(Finding(
                    "NEW_SOURCE_LOGIN", f"Login by '{ev.username}' from new external IP {ip}",
                    f"'{ev.username}' has never logged in from {ip} before; the address is outside the "
                    f"internal network.", Severity.medium, f"{ev.username}|{ip}", "T1078", timedelta(days=1)))

    if ev.event_type in LOGIN_TYPES and ip and (entry := _watchlisted(db, ip)):
        ok = ev.event_type == EventType.login_success
        out.append(Finding(
            "WATCHLIST_IP", f"{'Login' if ok else 'Login attempt'} from watchlisted IP {ip}",
            f"{ip} is on the watchlist ({entry.reason}). User '{ev.username}' on {ev.host}.",
            Severity.high if ok else Severity.medium, ip, "T1078", timedelta(hours=6)))

    static_rules = {
        EventType.log_cleared: ("LOG_CLEARED", "Security audit log cleared", Severity.critical, "T1070.001"),
        EventType.group_membership_change: ("PRIV_GROUP_CHANGE", "User added to privileged group",
                                            Severity.high, "T1098"),
        EventType.account_created: ("ACCOUNT_CREATED", "New user account created", Severity.medium, "T1136"),
        EventType.service_installed: ("SERVICE_INSTALLED", "New service installed", Severity.medium, "T1543.003"),
    }
    if ev.event_type in static_rules:
        rule, title, sev, mitre = static_rules[ev.event_type]
        out.append(Finding(rule, f"{title} on {ev.host}", ev.message[:1000], sev,
                           f"{ev.host}|{ev.username}", mitre, timedelta(hours=1)))

    if ev.source == "wazuh" and ev.severity in (Severity.high, Severity.critical) and not out:
        out.append(Finding("WAZUH_HIGH", f"Wazuh: {ev.message[:200]}", ev.message[:1000], ev.severity,
                           f"{ev.event_code}|{ev.host}", None, timedelta(hours=1)))
    return out


def _upsert_alert(db: Session, f: Finding, ev: SecurityEvent) -> tuple[Alert, bool]:
    ip = str(ev.src_ip) if ev.src_ip is not None else None
    existing = db.scalar(
        select(Alert).where(Alert.rule == f.rule, Alert.dedup_key == f.dedup_key,
                            Alert.status.notin_(CLOSED_ALERT_STATUSES),
                            Alert.last_seen >= ev.timestamp - f.window)
        .order_by(Alert.last_seen.desc()).limit(1).with_for_update()
    )
    if existing:
        linked = db.scalar(select(alert_events.c.event_id).where(
            alert_events.c.alert_id == existing.id, alert_events.c.event_id == ev.id))
        if linked is None:
            db.execute(alert_events.insert().values(alert_id=existing.id, event_id=ev.id))
            existing.event_count += 1
        existing.last_seen = max(existing.last_seen, ev.timestamp)
        existing.first_seen = min(existing.first_seen, ev.timestamp)
        if f.severity.rank > existing.severity.rank:  # escalation: e.g. failed attempt -> successful login
            existing.severity = f.severity
            existing.title = f.title[:255]
            existing._escalated = True  # transient flag for notifications (not a DB column)
        existing.description = f.description
        return existing, False
    events = [ev]
    if f.related:
        events += [e for e in db.scalars(select(SecurityEvent).where(*f.related)
                                         .order_by(SecurityEvent.timestamp).limit(1000)) if e.id != ev.id]
    alert = Alert(rule=f.rule, title=f.title[:255], description=f.description, severity=f.severity,
                  mitre_technique=f.mitre, dedup_key=f.dedup_key[:255], src_ip=ip,
                  username=None if f.rule in IP_KEYED_RULES else ev.username, host=ev.host,
                  event_count=len(events),
                  first_seen=min(e.timestamp for e in events), last_seen=ev.timestamp, events=events)
    db.add(alert)
    db.flush()
    return alert, True


def run_detection(db: Session, events: list[SecurityEvent], settings: Settings | None = None,
                  escalated: list[Alert] | None = None) -> list[Alert]:
    """Evaluate events (oldest first). Returns newly created alerts; existing alerts whose severity
    went up are appended to `escalated` (used for notifications). Caller commits."""
    s = settings or get_settings()
    created: list[Alert] = []
    for ev in sorted(events, key=lambda e: (e.timestamp, e.id)):
        for finding in evaluate(db, ev, s):
            alert, is_new = _upsert_alert(db, finding, ev)
            if is_new:
                created.append(alert)
            elif (escalated is not None and getattr(alert, "_escalated", False)
                  and alert not in escalated and alert not in created):
                escalated.append(alert)
    return created


