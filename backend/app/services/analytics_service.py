"""IP investigation, dashboard aggregation and security reports."""
import ipaddress
from datetime import datetime, timedelta, timezone

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.models.alert import Alert
from app.models.enums import CLOSED_ALERT_STATUSES, EventType, IncidentStatus, Severity
from app.models.event import SecurityEvent as E
from app.models.incident import Incident
from app.models.watchlist import WatchlistEntry
from app.schemas.alert import AlertOut
from app.services.detection.engine import is_internal
from app.schemas.event import EventOut
from app.schemas.misc import CountItem, DashboardSummary, IpInvestigation, SecurityReport, TimeBucket

SEV_POINTS = {Severity.critical: 40, Severity.high: 25, Severity.medium: 10, Severity.low: 3}


def _top(db: Session, col, *where, n: int = 10) -> list[CountItem]:
    rows = db.execute(select(col, func.count()).where(col.is_not(None), *where)
                      .group_by(col).order_by(func.count().desc()).limit(n))
    return [CountItem(key=str(k.value if hasattr(k, "value") else k), count=c) for k, c in rows]


def _group(db: Session, col, *where, model=E) -> dict[str, int]:
    rows = db.execute(select(col, func.count()).select_from(model).where(*where).group_by(col))
    return {(k.value if hasattr(k, "value") else str(k)): c for k, c in rows}


DOC_NETS = [ipaddress.ip_network(n) for n in ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24", "2001:db8::/32")]


def _ip_scope(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> str:
    """Human classification. Python's is_private also covers TEST-NET ranges, so check those first."""
    if any(ip in n for n in DOC_NETS if n.version == ip.version):
        return "documentation (TEST-NET, simulates internet)"
    if ip.is_loopback:
        return "loopback"
    if is_internal(str(ip)):
        return "private"
    for attr in ("is_multicast", "is_link_local", "is_reserved"):
        if getattr(ip, attr):
            return attr.removeprefix("is_").replace("_", "-")
    return "public" if ip.is_global else "special"


def _fill_sev(d: dict[str, int]) -> dict[str, int]:
    return {s.value: d.get(s.value, 0) for s in Severity}


def risk_level(score: int) -> str:
    return "critical" if score >= 70 else "high" if score >= 40 else "medium" if score >= 15 else "low"


def investigate_ip(db: Session, ip_str: str) -> IpInvestigation:
    ip = ipaddress.ip_address(ip_str)
    ip_s = str(ip)
    where = (E.src_ip == ip_s,)
    total, first, last = db.execute(select(func.count(), func.min(E.timestamp), func.max(E.timestamp))
                                    .where(*where)).one()
    by_type = _group(db, E.event_type, *where)
    fails = by_type.get("login_failure", 0)
    succ = by_type.get("login_success", 0)
    entry = db.scalar(select(WatchlistEntry).where(WatchlistEntry.network.op(">>=")(ip_s)).limit(1))
    alerts = list(db.scalars(select(Alert).where(Alert.src_ip == ip_s).order_by(Alert.last_seen.desc()).limit(50)))

    bucket = func.date_trunc("hour", E.timestamp)
    tl = db.execute(select(bucket, func.count(), func.count().filter(E.event_type == EventType.login_failure))
                    .where(*where).group_by(bucket).order_by(bucket.desc()).limit(168))
    timeline = sorted((TimeBucket(bucket=b, count=c, failures=f) for b, c, f in tl), key=lambda t: t.bucket)

    score = min(fails, 40) + (30 if entry else 0) + (20 if fails and succ else 0)
    score += sum(SEV_POINTS[a.severity] for a in alerts if a.status not in CLOSED_ALERT_STATUSES)
    score = min(score, 100)

    recent = db.scalars(select(E).where(*where).order_by(E.timestamp.desc()).limit(25))
    return IpInvestigation(
        ip=ip_s, version=ip.version, scope=_ip_scope(ip), watchlisted=entry is not None,
        watchlist_reason=entry.reason if entry else None, total_events=total, first_seen=first, last_seen=last,
        login_failures=fails, login_successes=succ, risk_score=score, risk_level=risk_level(score),
        targeted_users=_top(db, E.username, *where), hosts=_top(db, E.host, *where),
        event_types=[CountItem(key=k, count=v) for k, v in sorted(by_type.items(), key=lambda x: -x[1])],
        timeline=timeline, alerts=[AlertOut.model_validate(a) for a in alerts],
        recent_events=[EventOut.model_validate(e) for e in recent],
    )


def dashboard(db: Session, hours: int, now: datetime | None = None) -> DashboardSummary:
    now = now or datetime.now(timezone.utc)
    since = now - timedelta(hours=hours)
    w = (E.timestamp >= since,)
    by_sev = _group(db, E.severity, *w)
    by_type = _group(db, E.event_type, *w)
    open_a = (Alert.status.notin_(CLOSED_ALERT_STATUSES),)
    open_by_sev = _group(db, Alert.severity, *open_a, model=Alert)

    step = "hour" if hours <= 72 else "day"
    bucket = func.date_trunc(step, E.timestamp)
    rows = {b: (c, f) for b, c, f in db.execute(
        select(bucket, func.count(), func.count().filter(E.event_type == EventType.login_failure))
        .where(*w).group_by(bucket))}
    delta = timedelta(hours=1) if step == "hour" else timedelta(days=1)
    cur = since.replace(minute=0, second=0, microsecond=0)
    if step == "day":
        cur = cur.replace(hour=0)
    timeline = []
    while cur <= now:
        c, f = rows.get(cur, (0, 0))
        timeline.append(TimeBucket(bucket=cur, count=c, failures=f))
        cur += delta

    latest = db.scalars(select(Alert).order_by(Alert.last_seen.desc()).limit(8))
    return DashboardSummary(
        hours=hours, events_total=sum(by_sev.values()),
        events_by_severity={s.value: by_sev.get(s.value, 0) for s in Severity},
        events_by_os=_group(db, E.os_type, *w),
        login_failures=by_type.get("login_failure", 0), login_successes=by_type.get("login_success", 0),
        open_alerts=sum(open_by_sev.values()),
        open_alerts_by_severity={s.value: open_by_sev.get(s.value, 0) for s in Severity},
        open_incidents=db.scalar(select(func.count()).select_from(Incident).where(
            Incident.status.notin_([IncidentStatus.resolved, IncidentStatus.closed]))) or 0,
        top_source_ips=_top(db, E.src_ip, *w, E.event_type == EventType.login_failure, n=8),
        top_targeted_users=_top(db, E.username, *w, E.event_type == EventType.login_failure, n=8),
        top_rules=_top(db, Alert.rule, Alert.last_seen >= since, n=8),
        timeline=timeline, latest_alerts=[AlertOut.model_validate(a) for a in latest],
    )


def build_report(db: Session, date_from: datetime, date_to: datetime, author: str) -> SecurityReport:
    ew = (E.timestamp.between(date_from, date_to),)
    aw = (and_(Alert.last_seen >= date_from, Alert.first_seen <= date_to),)
    iw = (Incident.created_at.between(date_from, date_to),)
    alerts_by_rule = _top(db, Alert.rule, *aw, n=20)
    alerts_by_status = _group(db, Alert.status, *aw, model=Alert)
    attackers = _top(db, E.src_ip, *ew, E.event_type == EventType.login_failure, n=10)
    critical = list(db.scalars(select(Alert).where(*aw, Alert.severity == Severity.critical)
                               .order_by(Alert.last_seen.desc()).limit(25)))

    rules = {r.key for r in alerts_by_rule}
    rec: list[str] = []
    if rules & {"BRUTE_FORCE", "PASSWORD_SPRAY", "ACCOUNT_TARGETED"}:
        ips = ", ".join(a.key for a in attackers[:5])
        rec.append(f"Password-guessing activity detected. Block offending IPs at the firewall ({ips}), "
                   "enforce MFA and strong password policy, disable SSH password authentication.")
    if "BRUTE_FORCE_SUCCESS" in rules:
        rec.append("Possible account compromise: reset affected passwords, revoke sessions, review the hosts "
                   "for persistence (new users, services, scheduled tasks).")
    if "LOG_CLEARED" in rules:
        rec.append("Audit logs were cleared — treat the host as compromised and forward logs off-host in real time.")
    if rules & {"PRIV_GROUP_CHANGE", "ACCOUNT_CREATED"}:
        rec.append("Verify every new account and privileged group change against approved change requests.")
    if rules & {"OFF_HOURS_LOGIN", "NEW_SOURCE_LOGIN"}:
        rec.append("Confirm unusual logins (off-hours / new source IP) with the account owners.")
    if "WATCHLIST_IP" in rules:
        rec.append("Traffic from watchlisted addresses observed — confirm perimeter blocking is effective.")
    open_crit = sum(1 for a in critical if a.status not in CLOSED_ALERT_STATUSES)
    if open_crit:
        rec.append(f"{open_crit} critical alert(s) are still open — triage them first.")
    if not rec:
        rec.append("No significant threats detected in this period. Keep monitoring and review detection thresholds.")

    return SecurityReport(
        generated_at=datetime.now(timezone.utc), period_from=date_from, period_to=date_to, generated_by=author,
        events_total=db.scalar(select(func.count()).select_from(E).where(*ew)) or 0,
        events_by_severity=_fill_sev(_group(db, E.severity, *ew)),
        events_by_type=_group(db, E.event_type, *ew),
        events_by_host=_top(db, E.host, *ew),
        alerts_total=sum(alerts_by_status.values()),
        alerts_by_severity=_fill_sev(_group(db, Alert.severity, *aw, model=Alert)),
        alerts_by_rule=alerts_by_rule, alerts_by_status=alerts_by_status,
        incidents_total=db.scalar(select(func.count()).select_from(Incident).where(*iw)) or 0,
        incidents_by_status=_group(db, Incident.status, *iw, model=Incident),
        top_attacker_ips=attackers, top_targeted_users=_top(db, E.username, *ew,
                                                            E.event_type == EventType.login_failure),
        critical_alerts=[AlertOut.model_validate(a) for a in critical], recommendations=rec,
    )
