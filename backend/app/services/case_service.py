"""Alert triage and incident management."""
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.alert import Alert
from app.models.enums import AlertStatus, IncidentStatus, Severity
from app.models.incident import Incident, IncidentNote
from app.models.user import User, UserRole
from app.schemas.alert import AlertUpdate, IncidentCreate, IncidentUpdate
from app.services.audit_service import audit


class CaseError(ValueError):
    pass


def _check_assignee(db: Session, user_id: int | None) -> None:
    if user_id is None:
        return
    u = db.get(User, user_id)
    if u is None or not u.is_active or u.role == UserRole.viewer:
        raise CaseError("assignee must be an active admin or analyst")


def update_alert(db: Session, alert: Alert, data: AlertUpdate, actor: User) -> Alert:
    changes = data.model_dump(exclude_unset=True)
    if "assignee_id" in changes:
        _check_assignee(db, changes["assignee_id"])
    for k, v in changes.items():
        setattr(alert, k, v)
    audit(db, actor, "alert.update", f"alert:{alert.id}", {k: str(v) for k, v in changes.items()})
    db.commit()
    db.refresh(alert)
    return alert


def bulk_update_status(db: Session, ids: list[int], status, actor: User) -> int:
    alerts = _load_alerts(db, sorted(set(ids)))
    for a in alerts:
        a.status = status
    audit(db, actor, "alert.bulk_update", f"{len(alerts)} alerts",
          {"status": str(status.value), "ids": [a.id for a in alerts][:100]})
    db.commit()
    return len(alerts)


def _load_alerts(db: Session, ids: list[int]) -> list[Alert]:
    if not ids:
        return []
    alerts = list(db.scalars(select(Alert).where(Alert.id.in_(ids))))
    missing = set(ids) - {a.id for a in alerts}
    if missing:
        raise CaseError(f"unknown alert ids: {sorted(missing)}")
    return alerts


def create_incident(db: Session, data: IncidentCreate, actor: User) -> Incident:
    _check_assignee(db, data.assignee_id)
    alerts = _load_alerts(db, data.alert_ids)
    severity = data.severity or (Severity.max(*(a.severity for a in alerts)) if alerts else Severity.medium)
    inc = Incident(title=data.title, description=data.description, severity=severity,
                   assignee_id=data.assignee_id, created_by_id=actor.id)
    db.add(inc)
    db.flush()
    for a in alerts:
        a.incident_id = inc.id
        if a.status == AlertStatus.new:
            a.status = AlertStatus.in_progress
    audit(db, actor, "incident.create", f"incident:{inc.id}", {"alerts": data.alert_ids})
    db.commit()
    db.refresh(inc)
    return inc


def update_incident(db: Session, inc: Incident, data: IncidentUpdate, actor: User) -> Incident:
    changes = data.model_dump(exclude_unset=True, exclude={"add_alert_ids"})
    if "assignee_id" in changes:
        _check_assignee(db, changes["assignee_id"])
    for a in _load_alerts(db, data.add_alert_ids):
        a.incident_id = inc.id
    for k, v in changes.items():
        setattr(inc, k, v)
    if data.status in (IncidentStatus.resolved, IncidentStatus.closed):
        inc.closed_at = inc.closed_at or datetime.now(timezone.utc)
        for a in inc.alerts:  # closing an incident resolves its alerts
            if a.status not in (AlertStatus.resolved, AlertStatus.false_positive):
                a.status = AlertStatus.resolved
    elif data.status is not None:
        inc.closed_at = None
    audit(db, actor, "incident.update", f"incident:{inc.id}",
          {**{k: str(v) for k, v in changes.items()}, "add_alerts": data.add_alert_ids})
    db.commit()
    db.refresh(inc)
    return inc


def add_note(db: Session, inc: Incident, body: str, actor: User) -> IncidentNote:
    note = IncidentNote(incident_id=inc.id, author_id=actor.id, body=body)
    db.add(note)
    audit(db, actor, "incident.note", f"incident:{inc.id}")
    db.commit()
    db.refresh(note)
    return note


def alert_counts(db: Session, incident_ids: list[int]) -> dict[int, int]:
    if not incident_ids:
        return {}
    rows = db.execute(select(Alert.incident_id, func.count()).where(Alert.incident_id.in_(incident_ids))
                      .group_by(Alert.incident_id))
    return {i: c for i, c in rows}
