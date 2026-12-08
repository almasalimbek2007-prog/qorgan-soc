import csv
import html
import io
from datetime import datetime, timedelta, timezone
from ipaddress import IPv4Address, IPv6Address

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse, StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_viewer
from app.db.session import get_db
from app.models.alert import Alert
from app.models.user import User
from app.schemas.misc import DashboardSummary, IpInvestigation, SecurityReport
from app.services import analytics_service
from app.services.audit_service import audit

router = APIRouter(tags=["analytics"])


@router.get("/dashboard/summary", response_model=DashboardSummary, dependencies=[Depends(require_viewer)])
def dashboard_summary(hours: int = Query(24, ge=1, le=24 * 90), db: Session = Depends(get_db)):
    return analytics_service.dashboard(db, hours)


@router.get("/investigate/ip/{ip}", response_model=IpInvestigation)
def investigate_ip(ip: IPv4Address | IPv6Address, db: Session = Depends(get_db),
                   user: User = Depends(require_viewer)):
    audit(db, user, "investigate.ip", str(ip))
    db.commit()
    return analytics_service.investigate_ip(db, str(ip))


def _period(date_from: datetime | None, date_to: datetime | None) -> tuple[datetime, datetime]:
    to = date_to or datetime.now(timezone.utc)
    frm = date_from or to - timedelta(days=7)
    if to.tzinfo is None:
        to = to.replace(tzinfo=timezone.utc)
    if frm.tzinfo is None:
        frm = frm.replace(tzinfo=timezone.utc)
    if frm >= to or to - frm > timedelta(days=366):
        raise HTTPException(422, "invalid period (from < to, max 366 days)")
    return frm, to


@router.get("/reports/summary", response_model=SecurityReport)
def report_summary(date_from: datetime | None = None, date_to: datetime | None = None,
                   db: Session = Depends(get_db), user: User = Depends(require_viewer)):
    frm, to = _period(date_from, date_to)
    return analytics_service.build_report(db, frm, to, user.username)


@router.get("/reports/alerts.csv")
def report_alerts_csv(date_from: datetime | None = None, date_to: datetime | None = None,
                      db: Session = Depends(get_db), user: User = Depends(require_viewer)):
    frm, to = _period(date_from, date_to)
    rows = db.scalars(select(Alert).where(Alert.last_seen >= frm, Alert.first_seen <= to)
                      .order_by(Alert.last_seen.desc()).limit(50_000))
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "rule", "severity", "status", "title", "src_ip", "username", "host",
                "event_count", "first_seen", "last_seen", "mitre", "incident_id"])

    def safe(v: object) -> str:  # prevent CSV/Excel formula injection
        s = "" if v is None else str(v)
        return "'" + s if s[:1] in ("=", "+", "-", "@", "\t", "\r") else s

    for a in rows:
        w.writerow([safe(x) for x in (a.id, a.rule, a.severity.value, a.status.value, a.title, a.src_ip,
                                      a.username, a.host, a.event_count, a.first_seen.isoformat(),
                                      a.last_seen.isoformat(), a.mitre_technique, a.incident_id)])
    audit(db, user, "report.export_csv")
    db.commit()
    return StreamingResponse(iter([buf.getvalue()]), media_type="text/csv",
                             headers={"Content-Disposition": 'attachment; filename="qorgan-alerts.csv"'})


@router.get("/reports/summary.html", response_class=HTMLResponse)
def report_html(date_from: datetime | None = None, date_to: datetime | None = None,
                db: Session = Depends(get_db), user: User = Depends(require_viewer)):
    """Printable report (browser 'Print -> Save as PDF')."""
    frm, to = _period(date_from, date_to)
    r = analytics_service.build_report(db, frm, to, user.username)
    e = html.escape

    def table(head: list[str], rows: list[list[object]]) -> str:
        th = "".join(f"<th>{e(h)}</th>" for h in head)
        body = "".join("<tr>" + "".join(f"<td>{e(str(c))}</td>" for c in row) + "</tr>" for row in rows)
        return f"<table><tr>{th}</tr>{body or '<tr><td colspan=9>—</td></tr>'}</table>"

    doc = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>QORǴAN SOC report</title>
<style>body{{font-family:system-ui,sans-serif;margin:2rem;color:#111}}h1{{margin:0}}table{{border-collapse:collapse;
width:100%;margin:.5rem 0 1.5rem}}td,th{{border:1px solid #ccc;padding:4px 8px;text-align:left;font-size:13px}}
th{{background:#f0f2f5}}.kpi{{display:inline-block;margin:0 1.5rem 1rem 0}}.kpi b{{font-size:1.6rem;display:block}}</style>
</head><body>
<h1>QORǴAN SOC — Security Report</h1>
<p>Period: {e(f"{r.period_from:%Y-%m-%d %H:%M}")} — {e(f"{r.period_to:%Y-%m-%d %H:%M}")} UTC ·
Generated {e(f"{r.generated_at:%Y-%m-%d %H:%M}")} UTC by {e(r.generated_by)}</p>
<div><span class="kpi"><b>{r.events_total}</b>events</span><span class="kpi"><b>{r.alerts_total}</b>alerts</span>
<span class="kpi"><b>{r.alerts_by_severity.get('critical', 0)}</b>critical alerts</span>
<span class="kpi"><b>{r.incidents_total}</b>incidents</span></div>
<h2>Recommendations</h2><ul>{''.join(f'<li>{e(x)}</li>' for x in r.recommendations)}</ul>
<h2>Alerts by severity</h2>{table(['Severity', 'Count'], [[k, v] for k, v in r.alerts_by_severity.items()])}
<h2>Alerts by rule</h2>{table(['Rule', 'Count'], [[c.key, c.count] for c in r.alerts_by_rule])}
<h2>Top attacker IPs (failed logins)</h2>{table(['IP', 'Failures'], [[c.key, c.count] for c in r.top_attacker_ips])}
<h2>Most targeted accounts</h2>{table(['User', 'Failures'], [[c.key, c.count] for c in r.top_targeted_users])}
<h2>Critical alerts</h2>{table(['ID', 'Title', 'Status', 'Last seen'],
                               [[a.id, a.title, a.status.value, f"{a.last_seen:%Y-%m-%d %H:%M}"] for a in r.critical_alerts])}
<h2>Events by type</h2>{table(['Type', 'Count'], [[k, v] for k, v in r.events_by_type.items()])}
</body></html>"""
    return HTMLResponse(doc, headers={"Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'"})
